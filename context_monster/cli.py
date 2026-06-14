from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import __version__
from .app import run_app
from . import config as config_module
from .config import DEFAULT_CONFIG, load_config, load_models, save_config
from .server import serve
from .sessions import KNOWN_APPS, SessionManager
from .state import load_state, reset_state, update_state
from .thresholds import classify_usage, format_tokens
from .token_estimator import estimate_file_tokens, estimate_text_tokens


def print_state(state: dict) -> None:
    config = load_config()
    risk = classify_usage(
        state.get("tokens", 0),
        state.get("limit", 1),
        thresholds=config["thresholds"],
        min_size=config["min_size"],
        max_size=config["max_size"],
        task_changed=state.get("task_changed", False),
    )
    print(
        json.dumps(
            {
                "state": state,
                "percent": round(risk.percent, 4),
                "stage": risk.stage,
                "action": risk.action,
                "message": risk.message
            },
            indent=2,
        )
    )


def cmd_run(args: argparse.Namespace) -> None:
    config = load_config()
    port = args.port or config["port"]
    model = config["model"]

    print()
    print("  🐾  Context Monster v" + __version__)
    print(f"       Model : {model}")
    if not args.no_server:
        print(f"       Server: http://127.0.0.1:{port}/v1/usage")
    print("       Status: ✅ Running — the monster is alive!")
    print()
    print("  The monster auto-detects your IDE and tracks context per app.")
    print("  Double-click the monster to see details. Escape or Ctrl+C to quit.")
    print()
    sys.stdout.flush()

    run_app(start_server=not args.no_server, port=args.port)


def cmd_serve(args: argparse.Namespace) -> None:
    print(f"Context Monster usage server listening on http://127.0.0.1:{args.port}")
    serve(args.port, quiet=args.quiet)


def cmd_update(args: argparse.Namespace) -> None:
    if args.app:
        config = load_config()
        mgr = SessionManager(config)
        state = mgr.update_session(
            args.app,
            tokens=args.tokens,
            limit=args.limit,
            model_name=args.model,
            source=args.source,
            exact=args.exact,
            task=args.task,
        )
    else:
        state = update_state(
            tokens=args.tokens,
            limit=args.limit,
            model_name=args.model,
            source=args.source,
            exact=args.exact,
            task=args.task,
        )
    print_state(state)


def cmd_estimate(args: argparse.Namespace) -> None:
    if args.text is not None:
        tokens = estimate_text_tokens(args.text)
    else:
        tokens = estimate_file_tokens(args.file)
    if args.update:
        state = update_state(
            tokens=tokens,
            limit=args.limit,
            model_name=args.model,
            source="estimate",
            exact=False,
            task=args.task,
        )
        print_state(state)
    else:
        print(tokens)


def cmd_status(_args: argparse.Namespace) -> None:
    print_state(load_state())


def cmd_reset(args: argparse.Namespace) -> None:
    print_state(reset_state(args.model))


def cmd_models(_args: argparse.Namespace) -> None:
    data = load_models()
    print(json.dumps(data, indent=2))


def cmd_config(args: argparse.Namespace) -> None:
    config = load_config()
    if args.set:
        for item in args.set:
            key, _, value = item.partition("=")
            if not key or not _:
                raise SystemExit(f"Invalid setting: {item}")
            target = config
            parts = key.split(".")
            for part in parts[:-1]:
                target = target.setdefault(part, {})
            try:
                parsed = json.loads(value)
            except json.JSONDecodeError:
                parsed = value
            target[parts[-1]] = parsed
        save_config(config)
    print(
        json.dumps(
            {
                "config_path": str(config_module.CONFIG_PATH),
                "state_path": str(config_module.STATE_PATH),
                "config": config,
            },
            indent=2,
        )
    )


def cmd_register(args: argparse.Namespace) -> None:
    config = load_config()
    apps = config.setdefault("apps", {})

    if args.list:
        # Show all tracked apps (built-in + custom)
        all_apps = {**KNOWN_APPS, **apps}
        print(json.dumps({"apps": all_apps, "custom_overrides": apps}, indent=2))
        return

    if args.remove:
        removed = apps.pop(args.remove, None)
        if removed:
            save_config(config)
            print(f"Removed custom override for '{args.remove}'.")
            if args.remove in KNOWN_APPS:
                print(f"  (Built-in default for '{args.remove}' still active.)")
        else:
            print(f"No custom override for '{args.remove}' found.")
        return

    if not args.app or not args.model:
        raise SystemExit("Usage: context-monster register --app <name> --model <model>")

    apps[args.app] = {"model": args.model}
    save_config(config)
    print(f"Registered '{args.app}' with model '{args.model}'.")


def cmd_research(_args: argparse.Namespace) -> None:
    path = Path(__file__).resolve().parents[1] / "RESEARCH.md"
    if path.exists():
        print(path)
    else:
        print("https://github.com/Swaraj-sync/context-monster/blob/main/RESEARCH.md")


def cmd_sample(args: argparse.Namespace) -> None:
    config = load_config()
    limit = args.limit or config.get("sample_limit", 100000)
    steps = [0.05, 0.25, 0.50, 0.70, 0.82, 0.92]
    for step in steps:
        state = update_state(
            tokens=int(limit * step),
            limit=limit,
            model_name=args.model,
            source="sample",
            exact=True,
            task="sample animation",
        )
        risk = classify_usage(state["tokens"], state["limit"], thresholds=config["thresholds"])
        print(f"{step * 100:>5.1f}%  {risk.stage:<8} {format_tokens(state['tokens'])}/{format_tokens(limit)}  {risk.message}")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="context-monster", description="A pixel desktop monster for LLM context usage.")
    parser.add_argument("--version", action="version", version=f"Context Monster {__version__}")
    sub = parser.add_subparsers(required=True)

    run = sub.add_parser("run", help="start the desktop monster")
    run.add_argument("--no-server", action="store_true", help="do not start the local usage endpoint")
    run.add_argument("--port", type=int, default=None, help="local usage endpoint port")
    run.set_defaults(func=cmd_run)

    serve_parser = sub.add_parser("serve", help="start only the local usage endpoint")
    serve_parser.add_argument("--port", type=int, default=DEFAULT_CONFIG["port"])
    serve_parser.add_argument("--quiet", action="store_true")
    serve_parser.set_defaults(func=cmd_serve)

    update = sub.add_parser("update", help="send a real token count to the monster")
    update.add_argument("--tokens", type=int, required=True)
    update.add_argument("--limit", type=int)
    update.add_argument("--model")
    update.add_argument("--source", default="manual")
    update.add_argument("--exact", action="store_true")
    update.add_argument("--task")
    update.add_argument("--app", help="target a specific app session")
    update.set_defaults(func=cmd_update)

    estimate = sub.add_parser("estimate", help="estimate tokens from text or a UTF-8 file")
    source_group = estimate.add_mutually_exclusive_group(required=True)
    source_group.add_argument("--text")
    source_group.add_argument("--file")
    estimate.add_argument("--update", action="store_true", help="also update the monster")
    estimate.add_argument("--limit", type=int)
    estimate.add_argument("--model")
    estimate.add_argument("--task")
    estimate.set_defaults(func=cmd_estimate)

    status = sub.add_parser("status", help="print current usage and risk")
    status.set_defaults(func=cmd_status)

    reset = sub.add_parser("reset", help="reset usage to zero")
    reset.add_argument("--model")
    reset.set_defaults(func=cmd_reset)

    models = sub.add_parser("models", help="list built-in model context windows")
    models.set_defaults(func=cmd_models)

    config = sub.add_parser("config", help="show or update config")
    config.add_argument("--set", action="append", help="set config key, e.g. thresholds.compact=0.68")
    config.set_defaults(func=cmd_config)

    register = sub.add_parser("register", help="register or manage app-model mappings")
    register.add_argument("--app", help="application name (as shown in macOS Activity Monitor)")
    register.add_argument("--model", help="model preset to use for this app")
    register.add_argument("--list", action="store_true", help="list all tracked apps")
    register.add_argument("--remove", metavar="APP", help="remove a custom app override")
    register.set_defaults(func=cmd_register)

    research = sub.add_parser("research", help="print the research notes path")
    research.set_defaults(func=cmd_research)

    sample = sub.add_parser("sample", help="walk through the default thresholds")
    sample.add_argument("--limit", type=int)
    sample.add_argument("--model")
    sample.set_defaults(func=cmd_sample)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        args.func(args)
        return 0
    except KeyboardInterrupt:
        return 130
    except BrokenPipeError:
        return 1
    except Exception as exc:
        print(f"context-monster: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())

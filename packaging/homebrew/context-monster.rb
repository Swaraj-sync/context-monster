class ContextMonster < Formula
  include Language::Python::Virtualenv

  desc "Tiny pixel desktop monster that grows with LLM context usage"
  homepage "https://github.com/context-monster/context-monster"
  url "https://github.com/context-monster/context-monster/archive/refs/tags/v0.1.0.tar.gz"
  sha256 "PUT_RELEASE_TARBALL_SHA256_HERE"
  license "MIT"

  depends_on "python@3.14"
  depends_on "python-tk@3.14"

  def install
    virtualenv_install_with_resources
  end

  test do
    assert_match "Context Monster", shell_output("#{bin}/context-monster --version")
  end
end

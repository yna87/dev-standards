"""HTML をヘッドレス Chromium で PNG にする（見た目の確認用）。

使い方: python3 screenshot.py <in.html> <out.png> [幅=1720] [高さ=2600]
ブラウザは CHROME 環境変数 → Playwright のキャッシュ → PATH 上の chromium / google-chrome の順に探す。
"""
import glob
import os
import shutil
import subprocess
import sys


def find_browser():
    if os.environ.get("CHROME"):
        return os.environ["CHROME"]
    cands = sorted(glob.glob(os.path.expanduser("~/.cache/ms-playwright/chromium-*/chrome-linux*/chrome")), reverse=True)
    cands += sorted(glob.glob(os.path.expanduser("~/Library/Caches/ms-playwright/chromium-*/chrome-mac*/Chromium.app/Contents/MacOS/Chromium")), reverse=True)
    for c in cands:
        if os.access(c, os.X_OK):
            return c
    for name in ("chromium", "chromium-browser", "google-chrome", "google-chrome-stable"):
        if shutil.which(name):
            return shutil.which(name)
    sys.exit("Chromium が見つかりません。`npx playwright install chromium` で入れるか、CHROME にパスを設定してください")


def main():
    src, out = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
    w = sys.argv[3] if len(sys.argv) > 3 else "1720"
    h = sys.argv[4] if len(sys.argv) > 4 else "2600"
    extra = ["--force-dark-mode", "--blink-settings=preferredColorScheme=0"] if os.environ.get("DARK") else []
    subprocess.run([find_browser(), "--headless", "--no-sandbox", "--disable-gpu", "--hide-scrollbars",
                    f"--window-size={w},{h}", f"--screenshot={out}", *extra, "file://" + src],
                   check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print(out)


if __name__ == "__main__":
    main()

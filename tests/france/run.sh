set -euo pipefail
sha256sum -c checksums.txt
mkdir -p installed renders
cp -r base/assets installed/
unzip -oq overlay.zip -d installed
cp views/*.html installed/assets/
cp node_modules/babylonjs/babylon.js installed/assets/Code/
sha256sum installed/assets/Code/babylon.js
node pose.cjs "$PWD/installed/assets"
node test.cjs "$PWD/installed/assets"
export CHROME=$(command -v google-chrome)
python3 -m http.server 8321 --bind 127.0.0.1 --directory installed/assets &
server=$!
trap 'kill "$server"' EXIT
node render.cjs

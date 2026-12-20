set -euo pipefail
sha256sum -c checksums.txt
mkdir -p installed renders
cp -r base/assets installed/
unzip -oq overlay.zip -d installed
cp views/*.html installed/assets/
cp node_modules/babylonjs/babylon.js installed/assets/Code/
echo "e7489b1ba1044cb296b6cad3a5732309cc18fdc6873fd009dc585de34e4388e2  installed/assets/Code/babylon.js" | sha256sum -c -
node pose.cjs "$PWD/installed/assets"
node anatomy.cjs "$PWD/installed/assets"
node stride.cjs "$PWD/installed/assets" '*'
python3 mesh.py "*"
python3 mesh.py ru
node cloth.cjs "$PWD/installed/assets" ru
node cloth.cjs "$PWD/installed/assets" "*"
for nation in fr de gb am cn ja; do
  python3 mesh.py "$nation"
  node stride.cjs "$PWD/installed/assets" "$nation"
  node cloth.cjs "$PWD/installed/assets" "$nation"
done
node test.cjs "$PWD/installed/assets"
export CHROME=$(command -v google-chrome)
python3 -m http.server 8321 --bind 127.0.0.1 --directory installed/assets &
server=$!
trap 'kill "$server"' EXIT
node render.cjs

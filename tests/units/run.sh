set -euo pipefail
npm install --no-save --ignore-scripts --no-audit --no-fund babylonjs@9.35.0 playwright-core@1.53.2
mkdir -p fixture/assets/Code renders
cp node_modules/babylonjs/babylon.js fixture/assets/Code/
echo 'e7489b1ba1044cb296b6cad3a5732309cc18fdc6873fd009dc585de34e4388e2  fixture/assets/Code/babylon.js'|sha256sum -c -
printf original >fixture/assets/retained
touch fixture/assets/{index.html,Code/babylon_pixi_compat.js,Code/battleui.js}
(cd fixture && zip -qr ../fixture.apk assets)
(cd ../.. && gradle --no-daemon :app:importGameAssets -PgameApk=tests/units/fixture.apk)
mkdir -p installed
cp -r ../../app/build/generated/gameAssets installed/assets
python3 verify.py
cp test.html terrain_test.js installed/assets/
node ../france/test.cjs "$PWD/installed/assets"
node ../france/pose.cjs "$PWD/installed/assets"
for country in de gb ru fr '*' am cn ja;do python3 ../france/mesh.py "$country";done
export CHROME=$(command -v google-chrome)
python3 -m http.server 8323 --bind 127.0.0.1 --directory installed/assets >/dev/null 2>&1 &
server=$!
trap 'kill "$server"' EXIT
node check.cjs

set -eu
url=https://github.com/$GITHUB_REPOSITORY/releases/download/unity-17403-offline-r3
curl --retry 4 -fsSL "$url/Powerlust-1.74.03-offline.apk" -o base.apk
curl --retry 4 -fsSL "$url/AshThrone-R3-RestoreHD-Tap.zip" -o restored.zip
echo "8a33d9749a97b7b15d3751a41f503c2de388107339644682b7e34c4cf3a6cbf9  base.apk" | sha256sum -c
echo "829ff7f0b3c3d4f2978ecd799ce79fd4ec3b8ffbcd21677535d0e6ed3a677d7c  restored.zip" | sha256sum -c
python -m pip install -q UnityPy==1.25.4 astc-encoder-py==0.1.12 numpy pillow
cd field
python discover.py > wi
python catalog.py

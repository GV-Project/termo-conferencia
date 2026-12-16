#!/data/data/com.termux/files/usr/bin/bash
# Instala o necessário no Termux (rode uma vez)
pkg update -y
pkg install -y python git tesseract python-numpy python-pillow
pip install flask reportlab
termux-setup-storage
echo "Pronto. Para usar:  python app.py   e abra http://127.0.0.1:5000"

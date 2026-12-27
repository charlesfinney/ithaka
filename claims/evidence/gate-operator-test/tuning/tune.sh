IFS='|' read -r a b c <<< "$1"; python3 b_dev.py "$a" "$b" 24 8 "$c" 1

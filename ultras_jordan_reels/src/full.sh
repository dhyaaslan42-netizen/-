v=$1; cd /tmp/claude-0/s/555668909978/scratchpad; . ve/bin/activate; unset DRAFT; rm -f part_${v}_*.mp4
n=$(python -c "import v$v;print(v$v.C.n)"); for a in $(seq 0 90 $((n-1))); do echo $v $a $((a+90)); done | xargs -P ${2:-4} -L1 python render.py || { echo FAIL $v; exit 1; }
ls part_${v}_*.mp4 | sed "s/^/file /" > l$v.txt; ffmpeg -v error -y -f concat -i l$v.txt -c copy vid$v.mp4 && touch V$v.ok

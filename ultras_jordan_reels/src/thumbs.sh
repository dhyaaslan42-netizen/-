i=$1; for q in maxresdefault hqdefault hq1 hq2 hq3 maxres1 maxres2 maxres3; do curl -s -f -m 15 -o th/$i.$q.jpg https://i.ytimg.com/vi/$i/$q.jpg; done; exit 0

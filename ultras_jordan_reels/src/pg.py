import subprocess,urllib.parse
u="https://imgy.pro/alghad/907x511/u/2/2/4/9/9/حارس مرمى الفيصلي محمد الشطناوي يتصدى لكرة لاعب القادسية عمر سوما أمس - (تصوير: جهاد النجار).jpg"
subprocess.run(["curl","-sL","-m","25","-A","Mozilla/5.0","-o","web/ghad.jpg","-w","%{http_code}\n",urllib.parse.quote(u,safe=":/")])

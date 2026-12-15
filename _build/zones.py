# ADHD 以外的圖文專區（社群「已發」圖卡），由 build_site.py 匯入。
# 每個專區：dir（網址資料夾與 cards 子資料夾）、name、h1、lead、note（每頁固定提醒）、line（LINE 卡標題）、
# title／desc（專區首頁 SEO，desc 可用 {n} 代入則數）、about（JSON-LD）、series（與 adhd_sets.py 相同格式）。
from zone_emotion import ZONE as EMOTION
from zone_sleep import ZONE as SLEEP

ZONES = [EMOTION, SLEEP]

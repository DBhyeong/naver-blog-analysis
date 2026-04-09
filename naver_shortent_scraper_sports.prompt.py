# 네이버 숏텐츠 스크래핑 - 스포츠 5개 카테고리
# 카테고리별 시트로 엑셀 저장

import requests
from bs4 import BeautifulSoup
import pandas as pd
import time
import random
from datetime import datetime

# 카테고리별 URL (스포츠)
categories = {
    "스포츠종합": "https://search.naver.com/search.naver?category=%EC%8A%A4%ED%8F%AC%EC%B8%A0+%EC%A2%85%ED%95%A9&query=%E3%85%81%E3%85%81&sm=tab_sht.ctg&ssc=tab.shortents.all",
    "야구":      "https://search.naver.com/search.naver?category=%EC%95%BC%EA%B5%AC&query=%E3%85%81%E3%85%81&sm=tab_sht.ctg&ssc=tab.shortents.all",
    "해외축구":  "https://search.naver.com/search.naver?category=%ED%95%B4%EC%99%B8%EC%B6%95%EA%B5%AC&query=%E3%85%81%E3%85%81&sm=tab_sht.ctg&ssc=tab.shortents.all",
    "축구":      "https://search.naver.com/search.naver?category=%EC%B6%95%EA%B5%AC&query=%E3%85%81%E3%85%81&sm=tab_sht.ctg&ssc=tab.shortents.all",
    "해외야구":  "https://search.naver.com/search.naver?category=%ED%95%B4%EC%99%B8%EC%95%BC%EA%B5%AC&query=%E3%85%81%E3%85%81&sm=tab_sht.ctg&ssc=tab.shortents.all",
}

headers = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
    'Accept-Language': 'ko-KR,ko;q=0.9,en;q=0.8',
    'Accept-Encoding': 'gzip, deflate, br',
    'Connection': 'keep-alive',
    'Upgrade-Insecure-Requests': '1',
}

now = datetime.now()
now_display = now.strftime("%Y-%m-%d %H:%M")
now_file = now.strftime("%Y%m%d_%H%M")
output_file = f"C:\\down\\naver_shortents_sports_{now_file}.xlsx"

all_results = []

for cat_name, url in categories.items():
    print(f"\n[{cat_name}] 스크래핑 중...")
    time.sleep(random.uniform(1, 3))

    try:
        response = requests.get(url, headers=headers, timeout=10)
        response.raise_for_status()
        response.encoding = 'utf-8'

        soup = BeautifulSoup(response.text, 'html.parser')
        target_div = soup.find('div', {'data-template-id': 'shortents'})

        count = 0
        if target_div:
            nocrs = target_div.find_all('a', {'nocr': '1'})
            for nocr in nocrs:
                # text = nocr.text.strip()
                title_span = nocr.find('span', class_=lambda c: c and 'sds-comps-text-type-headline2' in c)
                text = title_span.text.strip() if title_span else None

                if text:
                    all_results.append({
                        '카테고리': cat_name,
                        '제목': text,
                        '수집일': now_display
                    })
                    count += 1
            print(f"  → {count}건 수집 완료")
        else:
            print(f"  → 숏텐츠 섹션 미발견")

    except Exception as e:
        print(f"  → 오류 발생: {e}")

df = pd.DataFrame(all_results)
df.to_excel(output_file, index=False, sheet_name='숏텐츠')
print(f"\n총 {len(all_results)}건 저장 완료: {output_file}")
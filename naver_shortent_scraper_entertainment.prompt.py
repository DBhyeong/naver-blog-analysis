# 네이버 숏텐츠 스크래핑 - 엔터/뷰티/패션 7개 카테고리
# 카테고리별 시트로 엑셀 저장

import requests
from bs4 import BeautifulSoup
import pandas as pd
import time
import random
from datetime import datetime

# 카테고리별 URL (데스크톱 형식)
categories = {
    "드라마": "https://search.naver.com/search.naver?category=%EB%93%9C%EB%9D%BC%EB%A7%88&query=%EC%88%8F%ED%85%90%EC%B8%A0&sm=tab_sht.ctg&ssc=tab.shortents.all",
    "뮤직": "https://search.naver.com/search.naver?category=%EB%AE%A4%EC%A7%81&query=%EC%88%8F%ED%85%90%EC%B8%A0&sm=tab_sht.ctg&ssc=tab.shortents.all",
    "영화": "https://search.naver.com/search.naver?category=%EC%98%81%ED%99%94&query=%EC%88%8F%ED%85%90%EC%B8%A0&sm=tab_sht.ctg&ssc=tab.shortents.all",
    "뷰티종합": "https://search.naver.com/search.naver?category=%ED%8C%A8%EC%85%98%EB%B7%B0%ED%8B%B0+%EC%A2%85%ED%95%A9&query=%EC%88%8F%ED%85%90%EC%B8%A0&sm=tab_sht.ctg&ssc=tab.shortents.all",
    "엔터종합": "https://search.naver.com/search.naver?category=%EC%97%94%ED%84%B0+%EC%A2%85%ED%95%A9&query=%EC%88%8F%ED%85%90%EC%B8%A0&sm=tab_sht.ctg&ssc=tab.shortents.all",
    "패션트렌드": "https://search.naver.com/search.naver?category=%ED%8C%A8%EC%85%98%ED%8A%B8%EB%A0%8C%EB%93%9C&query=%EC%88%8F%ED%85%90%EC%B8%A0&sm=tab_sht.ctg&ssc=tab.shortents.all",
    "뷰티": "https://search.naver.com/search.naver?category=%EB%B7%B0%ED%8B%B0&query=%EC%88%8F%ED%85%90%EC%B8%A0&sm=tab_sht.ctg&ssc=tab.shortents.all",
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
output_file = f"C:\\down\\naver_shortents_entertainment_{now_file}.xlsx"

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
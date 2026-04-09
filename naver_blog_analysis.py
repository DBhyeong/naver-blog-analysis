"""
네이버 블로그 게시글 목록 크롤링 스크립트

특정 네이버 블로그(dealsite)의 모든 게시글 목록을 수집하여
엑셀 파일로 저장하는 프로그램입니다.
"""

import requests
import json
from urllib.parse import unquote_plus
import pandas as pd
import time
from typing import List, Dict, Any
from concurrent.futures import ThreadPoolExecutor, as_completed


LIST_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    ),
    "Referer": "https://blog.naver.com/",
    "Accept": "application/json, text/plain, */*",
}


def fetch_single_page(blog_id: str, page: int, delay: float = 0.3,
                      max_retries: int = 4) -> List[Dict[str, Any]]:
    """
    단일 페이지를 요청하여 게시글 목록을 반환합니다.
    timeout/429/5xx 발생 시 지수 백오프로 재시도합니다.
    """
    url = (f"https://blog.naver.com/PostTitleListAsync.naver"
           f"?blogId={blog_id}&viewdate=&currentPage={page}"
           f"&categoryNo=0&parentCategoryNo=&countPerPage=30")

    backoff = 2.0
    for attempt in range(1, max_retries + 1):
        try:
            response = requests.get(url, headers=LIST_HEADERS, timeout=15)
            status = response.status_code
            print(f"[DEBUG] page {page} status_code: {status} (시도 {attempt})")

            if status == 200:
                response.encoding = 'utf-8'
                posts = parse_response(response, page)
                if delay > 0:
                    time.sleep(delay)
                return posts or []

            if status == 429 or 500 <= status < 600:
                wait = backoff * attempt
                print(f"[WARN] page {page} status {status} → {wait:.1f}s 대기 후 재시도")
                time.sleep(wait)
                continue

            # 그 외 응답코드는 즉시 중단
            print(f"[ERROR] page {page} 비정상 status {status}, 중단")
            return []

        except requests.exceptions.RequestException as e:
            wait = backoff * attempt
            print(f"[ERROR] page {page} 시도 {attempt} 실패: {e} → {wait:.1f}s 대기 후 재시도")
            time.sleep(wait)

    print(f"[ERROR] page {page} 최대 재시도({max_retries}) 초과, 빈 결과 반환")
    return []


def fetch_blog_posts(blog_id: str, start_page: int = 1, end_page: int = 413,
                     delay: float = 0.3, chunk_size: int = 20,
                     max_workers: int = 8) -> List[Dict[str, Any]]:
    """
    네이버 블로그의 게시글 목록을 청크 단위 병렬로 수집합니다.

    Args:
        blog_id: 블로그 ID
        start_page, end_page: 수집할 페이지 범위 (end_page 미포함)
        delay: 각 워커가 요청 후 대기할 시간(초) — 서버 부담 완화용
        chunk_size: 한 번에 병렬 처리할 페이지 수
        max_workers: 동시 실행할 스레드 수

    Returns:
        수집된 모든 게시글 정보를 담은 리스트 (페이지 순서 보존)
    """
    all_posts: List[Dict[str, Any]] = []
    pages = list(range(start_page, end_page))

    for i in range(0, len(pages), chunk_size):
        chunk = pages[i:i + chunk_size]
        print(f"[INFO] 청크 처리 중: pages {chunk[0]} ~ {chunk[-1]} ({len(chunk)}개)")

        chunk_results: Dict[int, List[Dict[str, Any]]] = {}
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            future_to_page = {
                executor.submit(fetch_single_page, blog_id, p, delay): p
                for p in chunk
            }
            for future in as_completed(future_to_page):
                page = future_to_page[future]
                chunk_results[page] = future.result()

        # 페이지 순서대로 합치기
        for p in chunk:
            all_posts.extend(chunk_results.get(p, []))

    return all_posts


def parse_response(response: requests.Response, page: int) -> List[Dict[str, Any]]:
    """
    HTTP 응답을 파싱하여 게시글 목록을 추출합니다.

    JSON 파싱에 실패할 경우 백슬래시 이스케이프 처리 후 재시도합니다.

    Args:
        response: requests 라이브러리의 Response 객체
        page: 현재 처리 중인 페이지 번호 (로깅용)

    Returns:
        파싱된 게시글 리스트, 실패 시 빈 리스트
    """
    try:
        # 1차 시도: 기본 JSON 파싱 (strict=False: 제어 문자 허용)
        data = json.loads(response.text, strict=False)
        print(f"[DEBUG] page {page} JSON 파싱 성공, postList 개수: {len(data.get('postList', []))}")
        return process_post_list(data)

    except json.JSONDecodeError as e:
        print(f"[DEBUG] page {page} 1차 JSON 파싱 실패: {e}")

        try:
            # 2차 시도: 백슬래시를 이중 백슬래시로 치환 후 재파싱
            # (잘못된 이스케이프 문자 처리)
            safe_text = response.text.replace('\\', '\\\\')
            data = json.loads(safe_text)
            print(f"[DEBUG] page {page} 2차 JSON 파싱 성공, postList 개수: {len(data.get('postList', []))}")
            return process_post_list(data)

        except Exception as e2:
            # 두 번의 시도 모두 실패한 경우
            print(f"[ERROR] page {page} error: {e2}")
            return []


def process_post_list(data: Dict[str, Any]) -> List[Dict[str, Any]]:
    """
    JSON 데이터에서 postList를 추출하고 제목을 디코딩합니다.

    Args:
        data: 파싱된 JSON 데이터 (딕셔너리)

    Returns:
        처리된 게시글 리스트
    """
    if "postList" not in data:
        return []

    post_list = data["postList"]

    # 각 게시글의 제목을 URL 디코딩하고 공백 제거
    for post in post_list:
        if "title" in post:
            # unquote_plus: URL 인코딩된 문자열 디코딩 (%XX 형식 → 실제 문자)
            # strip(): 앞뒤 공백 제거
            post["title"] = unquote_plus(post["title"]).strip()

    return post_list


def save_to_excel(posts: List[Dict[str, Any]], blog_id: str,
                  filename: str = None) -> None:
    if not posts:
        print("수집된 데이터가 없습니다.")
        return

    if filename is None:
        filename = f"naver_blog_postlist_{blog_id}.xlsx"

    df = pd.DataFrame(posts)

    # 필요한 컬럼만 선택 + 한글 컬럼명 매핑
    column_map = {
        "logNo": "글번호",
        "title": "제목",
        "addDate": "작성일",
        "categoryNo": "카테고리번호",
        "commentCount": "댓글수",
        "readCount": "조회수",
    }

    # 존재하는 컬럼만 필터링
    existing_cols = [col for col in column_map if col in df.columns]
    df = df[existing_cols].rename(columns=column_map)

    # URL 컬럼 추가
    df["URL"] = df["글번호"].apply(lambda x: f"https://m.blog.naver.com/{blog_id}/{x}")

    df.to_excel(filename, index=False)
    print(f"엑셀 파일로 저장 완료: {filename}")


def main():
    """
    메인 실행 함수

    네이버 블로그 '6630joy'의 게시글을 수집하여 엑셀로 저장합니다.
    """
    # 블로그 아이디 설정
    BLOG_ID = "6630joy" #블로그 아이디

    # 크롤링할 페이지 범위 (1페이지 ~ 64페이지)
    START_PAGE = 1
    END_PAGE = 70

    # 병렬 설정
    REQUEST_DELAY = 0.5   # 워커당 요청 후 대기시간
    CHUNK_SIZE = 20       # 한 청크당 페이지 수
    MAX_WORKERS = 3       # 동시 요청 스레드 수 (네이버 rate-limit 회피)
    
    print(f"[INFO] {BLOG_ID} 블로그 크롤링 시작...")
    print(f"[INFO] 페이지 범위: {START_PAGE} ~ {END_PAGE - 1}")
    print(f"[INFO] 병렬 설정: chunk={CHUNK_SIZE}, workers={MAX_WORKERS}")

    # 게시글 데이터 수집 (청크 병렬)
    all_posts = fetch_blog_posts(
        BLOG_ID, START_PAGE, END_PAGE,
        delay=REQUEST_DELAY, chunk_size=CHUNK_SIZE, max_workers=MAX_WORKERS,
    )

    # 수집 결과 출력
    print(f"[DEBUG] 전체 수집 post 개수: {len(all_posts)}")

    # 엑셀 파일로 저장
    save_to_excel(all_posts, BLOG_ID)


# 스크립트 직접 실행 시에만 main() 함수 호출
if __name__ == "__main__":
    main()
"""
コメント取得モジュール
YouTubeのURLまたはVideo IDを受け取り、コメントをリストで返す。

取得フィールド:
  - authorChannelId : ユーザー一意識別子
  - textOriginal    : コメント本文
  - publishedAt     : 投稿日時
  - likeCount       : いいね数
"""

import os
import re
import sys
import time
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError


def extract_video_id(url_or_id: str) -> str:
    """YouTubeのURLまたはVideo IDからVideo IDを抽出する"""
    # すでにIDだけの場合（11文字の英数字+記号）
    if re.match(r'^[A-Za-z0-9_\-]{11}$', url_or_id):
        return url_or_id

    # 各種URL形式に対応
    patterns = [
        r'(?:youtube\.com/watch\?.*v=)([A-Za-z0-9_\-]{11})',
        r'(?:youtu\.be/)([A-Za-z0-9_\-]{11})',
        r'(?:youtube\.com/embed/)([A-Za-z0-9_\-]{11})',
        r'(?:youtube\.com/shorts/)([A-Za-z0-9_\-]{11})',
    ]
    for pattern in patterns:
        m = re.search(pattern, url_or_id)
        if m:
            return m.group(1)

    raise ValueError(f"Video IDを抽出できませんでした: {url_or_id}")


def fetch_comments(url_or_id: str, max_comments: int = None) -> list:
    """
    指定動画の全コメントを取得してリストで返す。

    Args:
        url_or_id  : YouTubeのURLまたはVideo ID
        max_comments: 取得上限数（Noneで全件取得）

    Returns:
        コメントのリスト（各要素はdict）
    """
    api_key = os.environ.get("YOUTUBE_API_KEY")
    if not api_key:
        print("❌ 環境変数 YOUTUBE_API_KEY が設定されていません。")
        sys.exit(1)

    video_id = extract_video_id(url_or_id)
    youtube = build("youtube", "v3", developerKey=api_key)

    comments = []
    page_token = None
    page = 1

    print(f"  📥 コメント取得中 (Video ID: {video_id})")

    while True:
        try:
            response = youtube.commentThreads().list(
                part="snippet",
                videoId=video_id,
                maxResults=100,
                pageToken=page_token,
                textFormat="plainText",
                order="time"
            ).execute()

        except HttpError as e:
            if e.resp.status == 403:
                print(f"  ⚠️  コメントが無効化されているか権限エラー: {e}")
            elif e.resp.status == 429:
                print(f"  ⏳ レート制限。5秒待機して再試行します...")
                time.sleep(5)
                continue
            else:
                print(f"  ❌ APIエラー (status={e.resp.status}): {e}")
            break

        for item in response.get("items", []):
            snippet = item["snippet"]["topLevelComment"]["snippet"]
            comments.append({
                "authorChannelId": snippet.get("authorChannelId", {}).get("value", ""),
                "textOriginal":    snippet.get("textOriginal", ""),
                "publishedAt":     snippet.get("publishedAt", ""),
                "likeCount":       snippet.get("likeCount", 0),
            })

        print(f"  ページ {page:>4d} 完了 | 累計 {len(comments):>6,} 件", end="\r")
        page += 1

        if max_comments and len(comments) >= max_comments:
            comments = comments[:max_comments]
            break

        page_token = response.get("nextPageToken")
        if not page_token:
            break

    print(f"\n  ✅ 取得完了: {len(comments):,} 件")
    return comments

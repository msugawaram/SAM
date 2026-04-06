"""
炎上防止モデル システム

使い方:
  python main.py <YouTube URL> [<YouTube URL> ...]

オプション:
  --max N       取得するコメントの最大数（デフォルト: 500）
  --top N       B（記号）として表示するワード数（デフォルト: 15）

必要な環境変数:
  YOUTUBE_API_KEY    : YouTube Data API v3 のAPIキー
  ANTHROPIC_API_KEY  : Anthropic API のAPIキー

例:
  YOUTUBE_API_KEY=xxx ANTHROPIC_API_KEY=yyy python main.py "https://www.youtube.com/watch?v=xxxxx"
"""

import sys
import argparse
import math

from fetch_comments import fetch_comments
from analyze_lbsr import calc_L, extract_B, generate_S, generate_R


def print_divider(char="=", width=60):
    print(char * width)

def print_section(title: str):
    print_divider()
    print(f"  {title}")
    print_divider()

def format_output(urls: list, L: dict, B: list, S: dict, R: dict):
    """L・B・S・R の結果を整形して表示する"""

    print()
    print_divider("═")
    print("  📊 炎上防止モデル 分析レポート")
    if len(urls) == 1:
        print(f"  URL: {urls[0]}")
    else:
        print(f"  対象URL: {len(urls)} 件（統合分析）")
        for i, u in enumerate(urls, 1):
            print(f"    {i}. {u}")
    print_divider("═")

    # ── L（光源） ──────────────────────────────────
    print()
    print("【L：光源 — 観測者の熱量・注目度】")
    print(f"  コメント総数    : {L['comment_count']:,} 件")
    print(f"  ユニークユーザー: {L['unique_users']:,} 人")
    print(f"  リピーター数    : {L['repeat_users']:,} 人（複数回コメント）")
    print(f"  平均コメント長  : {L['avg_length']:.1f} 文字")
    print(f"  熱量スコア(L)   : {L['L_score']}")
    print()

    # ── B（記号） ──────────────────────────────────
    print("【B：記号 — この人物・コンテンツの特徴ワード】")
    if B:
        for i, (word, count) in enumerate(B, 1):
            bar = "█" * min(count // 5 + 1, 20)
            print(f"  {i:>2}. {word:<12} {count:>5,} 回  {bar}")
    else:
        print("  （抽出できませんでした）")
    print()

    # ── S（影） ────────────────────────────────────
    print("【S：影 — 記号の反対概念（無意識に蓄積されるイメージ）】")
    shadow_words = S.get("shadow_words", [])
    if shadow_words:
        for w in shadow_words:
            print(f"  ・{w}")
    else:
        print("  （生成できませんでした）")
    print()

    print("【S-NG：炎上につながりうる行動】")
    ng_behaviors = S.get("ng_behaviors", [])
    if ng_behaviors:
        for b in ng_behaviors:
            print(f"  ・{b}")
    else:
        print("  （生成できませんでした）")
    print()

    # ── R（実体） ──────────────────────────────────
    print("【R：実体 — 炎上が接続しうる社会的構造・規範】")
    social_structures = R.get("social_structures", [])
    if social_structures:
        for s in social_structures:
            print(f"  ・{s}")
    else:
        print("  （抽出できませんでした）")
    print()

    # ── 総括 ───────────────────────────────────────
    summary = R.get("summary", "")
    if summary:
        print("【総括】")
        print(f"  {summary}")
        print()

    # ── 炎上エネルギー概算 ─────────────────────────
    # E = S × R × sign(Δ)  の概念的スコア
    s_count = len(shadow_words)
    r_count = len(social_structures)
    E_raw = L["L_score"] * s_count * r_count
    print("【炎上エネルギー概算 E = L × |S| × |R|】")
    print(f"  E = {L['L_score']} × {s_count} × {r_count} = {E_raw:.2f}")
    print("  ※ |S|: 影の項目数, |R|: 社会構造の項目数（概念的スコア）")
    print()
    print_divider("═")


def analyze_urls(urls: list, max_comments: int, top_n: int):
    """複数URLのコメントを統合して1つの結果として分析する"""

    # Step 1: 全URLからコメント取得・統合
    print_section(f"🔍 分析開始（{len(urls)} 件のURLを統合）")
    print("\n[Step 1/4] コメント取得・統合")

    all_comments = []
    for i, url in enumerate(urls, 1):
        print(f"\n  ({i}/{len(urls)}) {url}")
        comments = fetch_comments(url, max_comments=max_comments)
        print(f"  → {len(comments):,} 件取得")
        all_comments.extend(comments)

    if not all_comments:
        print("  ❌ コメントが1件も取得できませんでした。")
        return

    print(f"\n  ✅ 統合完了: 合計 {len(all_comments):,} 件")

    # Step 2: L（光源）算出
    print("\n[Step 2/4] L（光源）算出")
    L = calc_L(all_comments)
    print(f"  ✅ 熱量スコア: {L['L_score']}")

    # Step 3: B（記号）抽出
    print("\n[Step 3/4] B（記号）自動抽出")
    B = extract_B(all_comments, top_n=top_n)
    print(f"  ✅ 上位ワード: {', '.join([w for w, _ in B[:5]])}")

    # Step 4: S・R 生成（Claude API）
    print("\n[Step 4/4] S（影）・R（実体）生成 [Claude API]")
    print("  S: 反対概念を生成中...")
    S = generate_S(B)
    print(f"  ✅ 影: {', '.join(S.get('shadow_words', [])[:3])}...")
    print("  R: 社会規範を分析中...")
    R = generate_R(all_comments, B, S)
    print(f"  ✅ 実体: {', '.join(R.get('social_structures', [])[:2])}...")

    # 結果表示
    format_output(urls, L, B, S, R)


def main():
    parser = argparse.ArgumentParser(
        description="炎上防止モデル：YouTubeコメントからL・B・S・Rを分析する",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__
    )
    parser.add_argument("urls", nargs="+", help="分析するYouTubeのURL（複数可）")
    parser.add_argument("--max",  type=int, default=500,
                        help="取得するコメントの最大数（デフォルト: 500）")
    parser.add_argument("--top",  type=int, default=15,
                        help="B（記号）として表示するワード数（デフォルト: 15）")

    args = parser.parse_args()

    print_divider("═")
    print("  🔥 炎上防止モデル v1.0")
    print("     光影理論：L × B → S → R → E")
    print_divider("═")

    analyze_urls(args.urls, max_comments=args.max, top_n=args.top)

    print("\n✅ 分析完了。")


if __name__ == "__main__":
    main()

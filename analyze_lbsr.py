"""
L・B・S・R 算出モジュール

L（光源）: コメントの量・長さ・リピーター数から熱量を定量化
B（記号）: コメント群から頻出する特徴ワードを自動抽出（Janome）
S（影）  : BをもとにClaude APIで反対概念を生成
R（実体）: コメント群からClaude APIで社会規範・構造を抽出
"""

import os
import re
import sys
import unicodedata
from collections import defaultdict, Counter

try:
    from janome.tokenizer import Tokenizer
except ImportError:
    raise ImportError("❌ janome が未インストールです: pip install janome")

try:
    import anthropic
except ImportError:
    raise ImportError("❌ anthropic が未インストールです: pip install anthropic")


# ── テキストクリーニング ─────────────────────────────────

def clean_text(text: str) -> str:
    text = re.sub(r"https?://\S+", "", text)
    text = re.sub(r"<[^>]+>", "", text)
    text = re.sub(r"&[a-z]+;", "", text)
    text = unicodedata.normalize("NFKC", text)
    # 絵文字除去
    emoji_pattern = re.compile(
        "[\U0001F600-\U0001F64F\U0001F300-\U0001F5FF"
        "\U0001F680-\U0001F6FF\U0001F1E0-\U0001F1FF"
        "\U00002700-\U000027BF\U0001F900-\U0001F9FF"
        "\U00002600-\U000026FF\uFE00-\uFE0F\u200d\u2640-\u2642]+",
        flags=re.UNICODE
    )
    text = emoji_pattern.sub("", text)
    text = re.sub(r"(.)\1{2,}", r"\1\1", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text

def is_valid(text: str) -> bool:
    if len(text) <= 2:
        return False
    if re.fullmatch(r"[\s\W]+", text):
        return False
    return True


# ── L（光源）算出 ────────────────────────────────────────

def calc_L(comments: list) -> dict:
    """
    コメントリストから熱量（L）を定量化する。

    指標:
      - comment_count    : 総コメント数
      - unique_users     : ユニークユーザー数
      - repeat_users     : 複数回コメントしたユーザー数
      - avg_length       : コメント平均文字数
      - total_length     : コメント総文字数
      - L_score          : 熱量スコア（0〜1の正規化値）
    """
    if not comments:
        return {"comment_count": 0, "unique_users": 0, "repeat_users": 0,
                "avg_length": 0.0, "total_length": 0, "L_score": 0.0}

    user_counts = Counter(c["authorChannelId"] for c in comments)
    lengths = [len(c["textOriginal"]) for c in comments]

    comment_count = len(comments)
    unique_users   = len(user_counts)
    repeat_users   = sum(1 for v in user_counts.values() if v > 1)
    avg_length     = sum(lengths) / len(lengths) if lengths else 0.0
    total_length   = sum(lengths)

    # L_score: (コメント数 × 平均長) を対数スケールで正規化（参考値）
    import math
    raw = math.log1p(comment_count) * math.log1p(avg_length)
    # 0〜1には正規化しない（絶対値として提示する）
    L_score = round(raw, 4)

    return {
        "comment_count": comment_count,
        "unique_users":  unique_users,
        "repeat_users":  repeat_users,
        "avg_length":    round(avg_length, 1),
        "total_length":  total_length,
        "L_score":       L_score,
    }


# ── B（記号）自動抽出 ────────────────────────────────────

# ストップワード（記号分析に不要な汎用語）
STOPWORDS = {
    # 代名詞・指示語
    "これ", "それ", "あれ", "こと", "もの", "ところ", "やつ",
    "ここ", "そこ", "あそこ", "どこ",
    # 汎用動詞・形容詞
    "する", "ある", "いる", "なる", "思う", "言う", "見る",
    "くる", "いく", "できる", "わかる", "よい", "いい", "ない",
    "ほしい", "みる", "おもう", "なん", "ほんと",
    # 数字・記号
    "1", "2", "3", "w", "笑", "草",
    # 配信用語（ノイズになりやすいもの）
    "配信", "動画", "チャンネル", "コメント", "視聴", "登録",
    "ライブ", "切り抜き", "投稿", "再生",
}

def extract_B(comments: list, top_n: int = 20) -> list:
    """
    コメント群から特徴ワード（記号B）を自動抽出する。

    Returns:
        [(word, count), ...] 頻度降順のリスト（top_n件）
    """
    print("  🔤 Janome 初期化中...")
    tokenizer = Tokenizer()
    print("  ✅ 完了")

    word_counter = Counter()
    valid_pos = {"名詞", "形容詞"}  # 記号抽出は名詞・形容詞に絞る

    cleaned_texts = [clean_text(c["textOriginal"]) for c in comments]
    cleaned_texts = [t for t in cleaned_texts if is_valid(t)]

    print(f"  🔍 {len(cleaned_texts):,} 件のコメントを形態素解析中...")
    for i, text in enumerate(cleaned_texts):
        for token in tokenizer.tokenize(text):
            pos     = token.part_of_speech.split(",")[0]
            surface = token.surface
            base    = token.base_form

            if pos not in valid_pos:
                continue
            if len(surface) < 2:
                continue
            if surface in STOPWORDS or base in STOPWORDS:
                continue
            if re.fullmatch(r"[0-9０-９]+", surface):
                continue

            word_counter[surface] += 1

        if (i + 1) % 1000 == 0:
            print(f"  {i+1:,} 件処理済み...", end="\r")

    print(f"\n  ✅ 形態素解析完了")
    return word_counter.most_common(top_n)


# ── S（影）・R（実体）生成（Claude API） ─────────────────

def call_claude(prompt: str, model: str = "claude-haiku-4-5-20251001") -> str:
    """Claude APIを呼び出してテキストを返す"""
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        print("❌ 環境変数 ANTHROPIC_API_KEY が設定されていません。")
        sys.exit(1)

    client = anthropic.Anthropic(api_key=api_key)
    message = client.messages.create(
        model=model,
        max_tokens=1024,
        messages=[{"role": "user", "content": prompt}]
    )
    return message.content[0].text.strip()


def generate_S(B_words: list) -> dict:
    """
    B（記号ワードリスト）から S（影：反対概念）を生成する。

    Returns:
        {
          "shadow_words": ["..."],           # 反対概念ワードリスト
          "ng_behaviors": ["..."],           # 炎上につながりうるNG行動
        }
    """
    words_str = "、".join([w for w, _ in B_words[:10]])

    prompt = f"""あなたは「記号と影の理論」を用いて炎上リスクを分析するアシスタントです。

以下は、ある人物・コンテンツに対して視聴者・ファンが抱いている印象を表すキーワードです：
【記号（B）】: {words_str}

これらの記号が強く提示されるほど、視聴者の無意識には「記号の反対概念（影）」が蓄積されます。

【タスク1】
上記の記号に対応する「影」となる反対概念を5〜8個、箇条書きで列挙してください。
形式: 「・〇〇」

【タスク2】
この「影」が表面化した場合に炎上につながりうる具体的なNG行動を3〜5個、箇条書きで列挙してください。
形式: 「・〇〇」

出力は以下の形式で：

【影（反対概念）】
・〇〇
・〇〇
...

【炎上につながりうるNG行動】
・〇〇
・〇〇
..."""

    response = call_claude(prompt)

    # パース
    shadow_words = []
    ng_behaviors = []
    current = None
    for line in response.splitlines():
        line = line.strip()
        if "影（反対概念）" in line:
            current = "shadow"
        elif "NG行動" in line:
            current = "ng"
        elif line.startswith("・") or line.startswith("-"):
            item = line.lstrip("・-").strip()
            if item:
                if current == "shadow":
                    shadow_words.append(item)
                elif current == "ng":
                    ng_behaviors.append(item)

    return {"shadow_words": shadow_words, "ng_behaviors": ng_behaviors}


def generate_R(comments: list, B_words: list, S_result: dict) -> dict:
    """
    コメント群・B・Sから R（実体：社会規範・構造）を抽出する。

    Returns:
        {
          "social_structures": ["..."],   # 関連する社会規範・構造
          "summary": "..."                # 一文でのまとめ
        }
    """
    # コメントサンプル（長めのものを最大30件）
    sorted_comments = sorted(comments, key=lambda c: len(c["textOriginal"]), reverse=True)
    sample_texts = [c["textOriginal"] for c in sorted_comments[:30]]
    sample_str = "\n".join(f"- {t[:100]}" for t in sample_texts)

    shadow_str = "、".join(S_result.get("shadow_words", []))
    b_str = "、".join([w for w, _ in B_words[:10]])

    prompt = f"""あなたは現代社会の構造・規範を分析するアシスタントです。

以下の情報をもとに、この炎上現象の根底にある社会的構造（実体 R）を分析してください。

【記号（B）】: {b_str}
【影（S）】: {shadow_str}

【コメントサンプル（視聴者の声）】
{sample_str}

【タスク】
上記のコメントと記号・影の分析から、この炎上が接続しうる社会的構造・規範・価値観を3〜5個抽出してください。
例：ルッキズム、男女平等意識、コンプライアンス重視、マッチョイズム、清純信仰 など

形式：
【社会的構造・実体（R）】
・〇〇：〇〇（一言説明）
・〇〇：〇〇
...

【一文まとめ】
〇〇〇〇（この人物・コンテンツが炎上するとすれば、社会のどのような意識と衝突するかを一文で）"""

    response = call_claude(prompt)

    # パース
    social_structures = []
    summary = ""
    current = None
    for line in response.splitlines():
        line = line.strip()
        if "社会的構造" in line or "実体" in line:
            current = "r"
        elif "一文まとめ" in line:
            current = "summary"
        elif line.startswith("・") or line.startswith("-"):
            item = line.lstrip("・-").strip()
            if item and current == "r":
                social_structures.append(item)
        elif current == "summary" and line and not line.startswith("【"):
            summary = line

    return {"social_structures": social_structures, "summary": summary}

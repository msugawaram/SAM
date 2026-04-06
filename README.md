# SAM — Shadow Accumulation Model

## SAMについて
SAMは、人間の記号論的な認知プロセス・処理プロセスの簡易的なモデルである。
このモデルは、「Vtuberは絵ではなく中身の人間に意識が向く」「顔出しNGの歌手の顔の話題が尽きない」などといった「意図したことと結果の相違」という二重性から着想を得ている。
下記に示す通り、人間の記号論的な認知プロセス・処理プロセスを、「光」「記号」「影」「実体」の4つの変数による力学として整理したものである。
この特徴から「Shadow Accumulation Model」と名づけ頭文字をとって「SAM」とした。


## SAMシステム
SAMモデルを元に企業や個人のブランディングに活用できるツールを提供する。
このツールを活用すると、分析対象の印象（＝記号）とその観測者の期待値がわかる。
また、記号の反対概念（影）を導き、評価を毀損しかねない行動などを事前に検出することでブランド維持を目指すものである。


## SAMのモデル
SAMの構造・モデルを下記に示す。
人間の記号論的な認知プロセス・処理プロセスを、「光」「記号」「影」「実体」の4つの変数による力学として説明する。

### 変数

* **$L$（Light）光源：期待・注目の強さ**
  記号の観測者の記号に対する熱量・エネルギー。例：アイドルに対するそのファンの熱量。
* **$B$（Symbol）記号：記号表現の強度**
  清楚、男らしい、クリーンなど、主体が提示する記号の徹底度合い。
* **$S$（Shadow）影：記号の反対概念の蓄積**
  記号の観測者の無意識に蓄積される、記号の反対概念。例：清楚なアイドル→枕営業、不倫、といった記号を破壊するような反対概念のイメージ。
* **$R$（Referent）実体：問題の質量**
  ルッキズム、資本主義、環境問題など、その概念が根ざす強固な構造。

### 構造

```mermaid
graph TD

    Light(("【光源:L】<br>観測者の注目・期待値<br>（暗黙的文脈の熱狂）"))
    Intent["【主体】<br>人気になりたい・印象を良くしたい"]
    B("【記号:B】<br>表現：清楚、かわいい、強い男、社会に迎合しない姿勢etc")
    S("【影:S】<br>記号の反対概念が無意識に蓄積<br>ビッチ、ずる賢い、言い訳、妥協")
    R(["【実体:R】<br>構造（フェミニズム、マッチョイムズ、ルッキズム、社会規範）"])

    Intent -- "手段として選択" --> B
    Light == "強い光を当てる<br>（期待値の上昇）" ==> B
    B -- "記号が光を遮ることで<br>影が増幅" --> S
    S -. "媒介的参照" .-> R
    R == "価値供給" ==> B
    S -- "発火：BとSのギャップが大きいほど非難が大きくなる" --> Intent
```

### 数式

#### 影の蓄積
$$S = L \times B$$

#### 炎上エネルギー
$$E = S \times R \times \text{sign}(\Delta), \quad \Delta \in \{+1, -1\}$$


## セットアップ

### 必要なもの

* Python 3.8 以上
* [YouTube Data API v3](https://console.cloud.google.com/) のAPIキー
* [Anthropic API](https://console.anthropic.com/) のAPIキー

### インストール

```bash
pip install google-api-python-client janome anthropic
```

## 使い方

### Windows（PowerShell）

```powershell
$env:YOUTUBE_API_KEY="your_youtube_api_key"
$env:ANTHROPIC_API_KEY="your_anthropic_api_key"
python main.py "https://www.youtube.com/watch?v=xxxxx"
```

### Mac / Linux（bash）

```bash
YOUTUBE_API_KEY="your_youtube_api_key" ANTHROPIC_API_KEY="your_anthropic_api_key" python main.py "https://www.youtube.com/watch?v=xxxxx"
```

### 複数URLをまとめて分析する

URLを並べると、全コメントを統合して1つの結果として分析します。

```powershell
python main.py "https://www.youtube.com/watch?v=xxxxx" "https://www.youtube.com/watch?v=yyyyy"
```

### オプション

| オプション | 説明 | デフォルト |
|---|---|---|
| `--max N` | 取得するコメントの最大数 | 500 |
| `--top N` | B（記号）として表示するワード数 | 15 |

例：コメントを100件に絞ってテスト実行

```powershell
python main.py "https://www.youtube.com/watch?v=xxxxx" --max 100
```

## 出力例

```
【L：光源 — 観測者の熱量・注目度】
  コメント総数    : 452 件
  ユニークユーザー: 363 人
  リピーター数    : 44 人（複数回コメント）
  平均コメント長  : 29.7 文字
  熱量スコア(L)   : 20.94

【B：記号 — この人物・コンテンツの特徴ワード】
   1. 可愛い          38 回  ████████
   2. 天然            22 回  █████
   3. 美人            18 回  ████
   ...

【S：影 — 記号の反対概念（無意識に蓄積されるイメージ）】
  ・不誠実さ、演技性
  ・計算高さ、打算性
  ...

【S-NG：炎上につながりうる行動】
  ・キャラクターとのギャップが露呈する言動
  ...

【R：実体 — 炎上が接続しうる社会的構造・規範】
  ・ルッキズム＆女性商品化：...
  ...

【炎上エネルギー概算 E = L × |S| × |R|】
  E = 20.94 × 7 × 5 = 732.81
```

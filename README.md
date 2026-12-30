# KiriKaku JP（キリカク JP）

**スパッと切りっぱなしのぶつ切り端と、軽やかなリズム感を持つ幾何学日本語ディスプレイフォント（SIL OFL 1.1）。**  
An energetic geometric flat-cut Japanese display font designed for posters, social media graphics, event banners, and bold headlines.

- **ライブ試し打ち＆ダウンロードページ（GitHub Pages）**: https://gitomochang.github.io/kirikaku-jp/
- **リリースダウンロード（ZIP 一式）**: [Releases](https://github.com/Gitomochang/kirikaku-jp/releases)

![KiriKaku JP v1.0.0 見本帳](./specimen/kirikaku_jp_specimen.png)

---

## 特徴 / Highlights
- **ハイブリッド設計**
  - **漢字・記号**：`Zen Kaku Gothic New Black` の整った骨格と鋭いぶつ切り端をベースに、直線を保った 2D 射影（台形テーパー）と控えめな傾き・バウンスを適用
  - **かな・日本語約物**：`RocknRoll One` の勢いある曲線とエッジを活かし、漢字と線幅・メトリクスを統一
- **収録文字数**：総計 **7,791 グリフ**（**JIS 第1・第2水準 漢字 6,682 字**、ひらがな・カタカナ・約物・全角記号・英数字）
- **単体でも混植でも使える**：内蔵の英数字も同じ幾何学カット調で揃えているため 1 フォント完結で使えます。また、手描き・切り文字系の欧文ディスプレイフォントと CSS 等で混植した際もサイズ・ベースライン（UPM 1000 / Ascender 800 / CapHeight 650）が自然に揃います。

## 制作背景 / Background
第26回世界スカウトジャンボリー（26WSJ Poland 2027）向けの日本語 SNS 広報テンプレートを制作する際、欧文見出し書体 `Bravely Script` と並べて使っても雰囲気やエッジ感が馴染む日本語見出しフォントを目指して制作しました。  
※本フォントは **SIL OFL 1.1 の独立したオープンソースフォント**であり、特定の大会・団体の公式フォントではありません。また、他社・大会公式フォントのグリフデータは一切含んでいません。

## 同梱ファイル / Files
- `fonts/KiriKakuJP-Regular.ttf`（2.38 MB — デスクトップ／Canva／Figma／Illustrator／PowerPoint 向け）
- `fonts/KiriKakuJP-Regular.woff2`（1.29 MB — Web／HTML テンプレート向け軽量版）
- `specimen/kirikaku_jp_specimen.png`（見本帳画像）
- `scripts/build_kirikaku_jp.py`（再現ビルドスクリプト）
- `OFL.txt`（SIL Open Font License 1.1 ライセンス全文）

## 使い方 / Usage

### デスクトップ・デザインツール
`fonts/KiriKakuJP-Regular.ttf` を OS にインストール、または Canva / Figma 等にアップロードして **`KiriKaku JP`** を選択してください。

### Web / CSS
```css
@font-face {
  font-family: "KiriKaku JP";
  src: url("./fonts/KiriKakuJP-Regular.woff2") format("woff2"),
       url("./fonts/KiriKakuJP-Regular.ttf") format("truetype");
  font-weight: 400;
  font-style: normal;
  font-display: swap;
}

.headline {
  /* お好みの欧文ディスプレイ書体を先に置くと英数字だけ自動で混植できます */
  font-family: "YourLatinDisplayFont", "KiriKaku JP", sans-serif;
}
```

## ライセンス・クレジット / License & Credits
本フォントは **SIL Open Font License, Version 1.1** のもとで公開されています（個人利用・商用利用・Web 埋め込み・改変・再配布可／フォント単体の有償販売は不可）。詳細は [`OFL.txt`](./OFL.txt) をご覧ください。

- Derived from **Zen Kaku Gothic New** — Copyright 2022 The Zen Kaku Gothic Project Authors (https://github.com/googlefonts/zen-kakugothic)
- Derived from **RocknRoll One** — Copyright 2020 The RocknRoll Project Authors (https://github.com/fontworks-fonts/RocknRoll)

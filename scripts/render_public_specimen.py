import json
import os
from PIL import Image, ImageDraw, ImageFont

PKG_DIR = "/home/antigravity/kirikaku-jp"
FONT_TTF = os.path.join(PKG_DIR, "fonts", "KiriKakuJP-Regular.ttf")
UI_FONT = "/home/antigravity/bravely-jp-prototype/fonts/ZenMaruGothic-Bold.ttf"
OUT_PNG = os.path.join(PKG_DIR, "specimen", "kirikaku_jp_specimen.png")


def main():
    with open(os.path.join(PKG_DIR, "qa_report.json"), "r", encoding="utf-8") as fp:
        qa = json.load(fp)

    W, H = 1920, 2480
    BG = (247, 245, 242)
    WHITE = (255, 255, 255)
    INK = (20, 23, 30)
    CRIMSON = (214, 52, 64)
    INDIGO = (48, 42, 102)
    FOREST = (44, 134, 96)
    AMBER = (232, 154, 28)

    img = Image.new("RGB", (W, H), BG)
    draw = ImageDraw.Draw(img)

    ui_sm = ImageFont.truetype(UI_FONT, 18)
    ui_md = ImageFont.truetype(UI_FONT, 24)

    f_110 = ImageFont.truetype(FONT_TTF, 110)
    f_74 = ImageFont.truetype(FONT_TTF, 74)
    f_56 = ImageFont.truetype(FONT_TTF, 56)
    f_44 = ImageFont.truetype(FONT_TTF, 44)
    f_38 = ImageFont.truetype(FONT_TTF, 38)
    f_34 = ImageFont.truetype(FONT_TTF, 34)

    # Top Hero Banner
    draw.rectangle([(0, 0), (W, 250)], fill=INDIGO)
    draw.rectangle([(0, 238), (640, 250)], fill=CRIMSON)
    draw.rectangle([(640, 238), (1280, 250)], fill=AMBER)
    draw.rectangle([(1280, 238), (1920, 250)], fill=FOREST)

    draw.text((64, 148), "KiriKaku JP", font=f_110, fill=WHITE, anchor="ls")
    draw.text((790, 142), "キリカク JP", font=f_74, fill=(255, 224, 112), anchor="ls")
    draw.text(
        (64, 206),
        f"v1.0.0  |  総グリフ数 {qa['total_processed']}（JIS 第1・第2水準 漢字 6,682字）  |  TTF {qa['ttf_bytes']/1024/1024:.2f} MB / WOFF2 {qa['woff2_bytes']/1024/1024:.2f} MB  |  SIL OFL 1.1",
        font=ui_sm,
        fill=(216, 212, 238),
        anchor="ls",
    )

    # Section 1: Big Display Showcase
    y = 284
    draw.rounded_rectangle([(44, y), (W - 44, y + 410)], radius=20, fill=WHITE, outline=(224, 220, 216), width=2)
    draw.rounded_rectangle([(44, y), (60, y + 410)], radius=8, fill=CRIMSON)
    draw.text((84, y + 46), "見出し・ディスプレイ組版サンプル", font=ui_md, fill=INK, anchor="ls")

    draw.text((84, y + 165), "勇気をもって、新しい世界へ！", font=f_74, fill=INK, anchor="ls")
    draw.text((84, y + 258), "スパッとぶつ切り＆軽快なリズムの日本語見出し書体", font=f_56, fill=(42, 46, 58), anchor="ls")
    draw.text((84, y + 340), "2027 SUMMER ADVENTURE  仲間と挑む、忘れられない17日間！", font=f_44, fill=CRIMSON, anchor="ls")

    # Section 2: Full Kana, Punctuation, ASCII
    y += 438
    draw.rounded_rectangle([(44, y), (W - 44, y + 575)], radius=20, fill=WHITE, outline=(224, 220, 216), width=2)
    draw.rounded_rectangle([(44, y), (60, y + 575)], radius=8, fill=INDIGO)
    draw.text((84, y + 46), "ひらがな・カタカナ・約物・英数字", font=ui_md, fill=INK, anchor="ls")

    rows = [
        ("ひらがな", "あいうえおかきくけこさしすせそたちつてとなにぬねのはひふへほまみむめもやゆよらりるれろわをん"),
        ("濁音・小書", "がぎぐげござじずぜぞだぢづでどばびぶべぼぱぴぷぺぽぁぃぅぇぉっゃゅょ"),
        ("カタカナ", "アイウエオカキクケコサシスセソタチツテトナニヌネノハヒフヘホマミムメモヤユヨラリルレロワヲン"),
        ("濁音・約物", "ガギグゲゴザジズゼゾダヂヅデドバビブベボパピプペポァィゥェォッャュョー！？・「」『』（）【】、。"),
        ("英数字", "ABCDEFGHIJKLMNOPQRSTUVWXYZ  abcdefghijklmnopqrstuvwxyz  0123456789 !?"),
    ]
    ry = y + 110
    for label, txt in rows:
        draw.rounded_rectangle([(84, ry - 30), (208, ry + 6)], radius=6, fill=(238, 236, 246))
        draw.text((146, ry - 4), label, font=ImageFont.truetype(UI_FONT, 16), fill=INDIGO, anchor="ms")
        draw.text((230, ry), txt, font=f_34, fill=INK, anchor="ls")
        ry += 90

    # Section 3: Kanji Legibility (JIS 1 & JIS 2)
    y += 603
    draw.rounded_rectangle([(44, y), (W - 44, y + 365)], radius=20, fill=WHITE, outline=(224, 220, 216), width=2)
    draw.rounded_rectangle([(44, y), (60, y + 365)], radius=8, fill=FOREST)
    draw.text((84, y + 46), "JIS 第1・第2水準 漢字収録チェック（6,682字）", font=ui_md, fill=INK, anchor="ls")

    draw.text((84, y + 124), "冒険・挑戦・国際交流・自然体験・野外活動・森林浴・登山・星空観察", font=f_44, fill=INK, anchor="ls")
    draw.text((84, y + 206), "高画数チェック： 鬱 響 議 驚 警 鑑 譲 醸 躍 繊 襲 露 覇 魔 鶴 麗 鷹 鷲 薔 薇 齋 龍 龜", font=f_38, fill=(38, 42, 52), anchor="ls")
    draw.text((84, y + 286), "地名・人名例： 富士山・桜・青海波・那須・可児・札幌・那覇・渡邊・髙橋・齋藤・櫻井", font=f_38, fill=(58, 62, 74), anchor="ls")

    # Section 4: Poster / SNS Card Mockups
    y += 396
    draw.text((60, y + 22), "ポスター・SNS バナー使用例", font=ui_md, fill=INK, anchor="ls")
    ctop = y + 44
    ch = 500
    col_w = (W - 88 - 48) // 3

    mockups = [
        (CRIMSON, INDIGO, AMBER, "OUTDOOR FEST 2027", "自然のなかへ", "飛び出そう！", "夏休みアウトドア体験 参加者募集中"),
        (INDIGO, FOREST, CRIMSON, "DESIGN & TYPE", "切りっぱなしの", "エッジが映える！", "ポスター・サムネイル・見出しに最適"),
        (FOREST, AMBER, INDIGO, "OPEN SOURCE FONT", "JIS 第2水準まで", "まるごと収録！", "SIL OFL 1.1 で商用・個人利用OK"),
    ]
    for i, (bg, diag, strip, k_top, l1, l2, sub) in enumerate(mockups):
        cx0 = 44 + i * (col_w + 24)
        cx1 = cx0 + col_w
        cy0, cy1 = ctop, ctop + ch
        draw.rounded_rectangle([(cx0, cy0), (cx1, cy1)], radius=24, fill=bg)
        draw.polygon([(cx0, cy1 - 80), (cx1, cy1 - 125), (cx1, cy1), (cx0, cy1)], fill=diag)
        draw.rectangle([(cx0, cy1 - 18), (cx1, cy1)], fill=strip)

        draw.text((cx0 + 32, cy0 + 82), k_top, font=f_38, fill=(255, 234, 150), anchor="ls")
        draw.text((cx0 + 32, cy0 + 182), l1, font=f_74, fill=WHITE, anchor="ls")
        draw.text((cx0 + 32, cy0 + 274), l2, font=f_74, fill=WHITE, anchor="ls")
        draw.text((cx0 + 32, cy0 + 352), sub, font=f_34, fill=(242, 244, 248), anchor="ls")
        draw.text((cx0 + 32, cy1 - 38), "KIRIKAKU JP  v1.0.0  SIL OFL 1.1", font=ImageFont.truetype(FONT_TTF, 24), fill=WHITE, anchor="ls")

    img.save(OUT_PNG)
    print(f"Saved public specimen: {OUT_PNG}")


if __name__ == "__main__":
    main()

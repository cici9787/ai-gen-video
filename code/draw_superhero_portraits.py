"""Draw eight original, stylized hero portraits using Pillow (no downloaded art)."""

from io import BytesIO
from PIL import Image, ImageDraw


W, H = 600, 720
PALETTES = [
    ("#204674", "#2869AA", "#DC4B51", "#FFD26B"),  # Superman
    ("#1B2538", "#30394B", "#171F2C", "#F5C64C"),  # Batman
    ("#494167", "#A73042", "#254D88", "#E8BF59"),  # Wonder Woman
    ("#51273B", "#C72F36", "#AE2738", "#F6D268"),  # Flash
    ("#193959", "#CB3549", "#234E82", "#F2F2F3"),  # Spider-Man
    ("#3E3150", "#B93C39", "#B93C39", "#F2C55D"),  # Iron Man
    ("#342654", "#253865", "#C43744", "#F1CA72"),  # Doctor Strange
    ("#482A53", "#9D2A57", "#A52B56", "#F07FA7"),  # Scarlet Witch
]


def render(index):
    """Return PNG bytes for a distinct, illustrated character silhouette."""
    background, suit, cape, accent = PALETTES[index]
    im = Image.new("RGBA", (W, H), background)
    d = ImageDraw.Draw(im)
    d.ellipse((65, 35, 535, 505), fill="#FFFFFF12", outline=accent, width=5)
    d.ellipse((115, 85, 485, 455), outline="#FFFFFF30", width=3)
    # Cape and upper body, with a separate silhouette and shoulder highlights.
    d.polygon([(210, 345), (95, 455), (15, 700), (585, 700), (505, 455), (390, 345)], fill=cape)
    d.polygon([(215, 348), (88, 440), (42, 700), (558, 700), (512, 440), (385, 348)], fill=suit)
    d.polygon([(208, 375), (82, 474), (62, 664), (137, 530)], fill="#FFFFFF24")
    d.polygon([(392, 375), (518, 474), (538, 664), (463, 530)], fill="#00000032")
    d.polygon([(190, 365), (300, 455), (410, 365), (360, 346), (240, 346)], fill=accent)
    skin = "#E3AA86"
    if index in (0, 2, 6, 7):
        d.ellipse((209, 105, 391, 355), fill=skin)
        d.polygon([(205, 183), (218, 104), (280, 76), (368, 103), (400, 184), (374, 138), (287, 126), (228, 154)], fill="#202034" if index != 7 else "#632645")
        d.arc((255, 242, 350, 306), 18, 160, fill="#633A42", width=5)
        d.line([(253, 232), (278, 229)], fill="#403047", width=6)
        d.line([(322, 229), (347, 232)], fill="#403047", width=6)
    else:
        d.ellipse((205, 100, 395, 360), fill=suit)
    if index == 0:  # swept hair, bright chest shield and cape
        d.polygon([(204, 149), (240, 82), (324, 70), (393, 113), (374, 151), (312, 111), (250, 143)], fill="#151A32")
        d.polygon([(234, 465), (300, 435), (366, 465), (350, 527), (300, 552), (250, 527)], fill="#DE4650", outline=accent)
        d.line([(261, 488), (341, 488)], fill=accent, width=13)
        d.line([(265, 515), (330, 515)], fill=accent, width=10)
    elif index == 1:  # pointy cowl, white eyes, bat emblem
        d.polygon([(208, 222), (216, 65), (257, 140), (340, 140), (384, 65), (394, 227)], fill="#161D2C")
        d.polygon([(230, 245), (285, 256), (276, 270), (244, 266)], fill="#E9F2FF")
        d.polygon([(370, 245), (315, 256), (324, 270), (356, 266)], fill="#E9F2FF")
        d.ellipse((235, 453, 365, 515), fill=accent)
        d.polygon([(250, 477), (280, 477), (300, 464), (320, 477), (350, 477), (337, 493), (314, 491), (300, 504), (286, 491), (263, 493)], fill="#192233")
    elif index == 2:  # tiara and lasso
        d.polygon([(207, 172), (229, 104), (295, 139), (363, 104), (395, 172), (305, 159)], fill=accent)
        d.polygon([(300, 123), (311, 144), (300, 159), (289, 144)], fill="#D8404B")
        d.polygon([(204, 416), (300, 455), (396, 416), (350, 510), (250, 510)], fill="#F0C765")
        d.arc((384, 428, 566, 665), 25, 330, fill=accent, width=15)
    elif index == 3:  # ear lightning bolts and chest lightning
        d.polygon([(207, 213), (157, 195), (181, 213), (150, 258), (215, 236)], fill=accent)
        d.polygon([(393, 213), (443, 195), (419, 213), (450, 258), (385, 236)], fill=accent)
        d.ellipse((235, 455, 365, 585), fill="#F5EAE0")
        d.polygon([(317, 465), (263, 525), (300, 525), (281, 573), (342, 508), (307, 508)], fill=accent)
        d.polygon([(238, 237), (289, 252), (278, 267), (246, 264)], fill="#F5F2EB")
        d.polygon([(362, 237), (311, 252), (322, 267), (354, 264)], fill="#F5F2EB")
    elif index == 4:  # web motif on mask and costume
        for off in (-70, -35, 0, 35, 70):
            d.line([(300 + off, 115), (300 + off // 2, 338)], fill="#273F63", width=4)
        for y in (158, 204, 253, 304):
            d.arc((205, y - 33, 395, y + 44), 0, 180, fill="#273F63", width=4)
        d.polygon([(219, 231), (279, 247), (272, 276), (226, 265)], fill="#F4F7FD")
        d.polygon([(381, 231), (321, 247), (328, 276), (374, 265)], fill="#F4F7FD")
        d.ellipse((278, 456, 322, 500), fill="#17253A")
        for x in (250, 270, 330, 350):
            d.line([(300, 478), (x, 452)], fill="#18263A", width=8)
            d.line([(300, 478), (x, 510)], fill="#18263A", width=8)
    elif index == 5:  # mechanical face and glowing arc reactor
        d.polygon([(230, 121), (370, 121), (396, 194), (370, 345), (230, 345), (204, 194)], fill="#F3C35B")
        d.polygon([(225, 124), (375, 124), (350, 201), (250, 201)], fill="#AE383B")
        d.polygon([(240, 237), (289, 251), (273, 263), (237, 258)], fill="#DEF9FF")
        d.polygon([(360, 237), (311, 251), (327, 263), (363, 258)], fill="#DEF9FF")
        d.polygon([(250, 287), (350, 287), (330, 326), (270, 326)], fill="#A73B35")
        d.ellipse((249, 451, 351, 553), fill="#F3C35B")
        d.ellipse((265, 467, 335, 537), fill="#C9F8FF")
        d.ellipse((280, 482, 320, 522), fill="#F8FFFF")
    elif index == 6:  # high cloak collar and magic rings
        d.polygon([(213, 351), (165, 247), (226, 295), (252, 404)], fill="#C73441")
        d.polygon([(387, 351), (435, 247), (374, 295), (348, 404)], fill="#C73441")
        d.ellipse((260, 451, 340, 531), outline=accent, width=13)
        d.arc((60, 390, 250, 600), 15, 325, fill="#F0C760", width=12)
        d.arc((35, 366, 275, 628), 20, 290, fill="#F0C760", width=4)
    elif index == 7:  # red headpiece and magic effect
        d.polygon([(205, 192), (210, 77), (270, 127), (300, 88), (330, 127), (390, 77), (395, 192), (344, 164), (300, 195), (256, 164)], fill="#A52553")
        d.ellipse((55, 406, 165, 516), fill="#F07FA755", outline=accent, width=8)
        d.ellipse((435, 406, 545, 516), fill="#F07FA755", outline=accent, width=8)
        d.arc((28, 378, 192, 548), 10, 310, fill=accent, width=5)
        d.arc((408, 378, 572, 548), 10, 310, fill=accent, width=5)
    # Framing and subtle ground shadow.
    d.ellipse((145, 662, 455, 701), fill="#0B102070")
    output = BytesIO()
    im.save(output, format="PNG", optimize=True)
    return output.getvalue()
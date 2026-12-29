import io

from PIL import Image, ImageDraw


def fixture(kind="Coffee mug"):
    im = Image.new("RGB", (480, 480), "#fffaf0")
    d = ImageDraw.Draw(im)
    blue = "#2249ce"
    if kind == "Coffee mug":
        d.ellipse((257, 172, 425, 331), outline=blue, width=27)
        d.rounded_rectangle((93, 120, 335, 380), 35, fill=blue)
        d.ellipse((93, 95, 335, 155), fill="#312022", outline="#5e91ff", width=10)
    elif kind == "Water bottle":
        d.rounded_rectangle((180, 72, 300, 164), 20, fill=blue)
        d.rounded_rectangle((135, 143, 345, 426), 60, fill=blue)
        d.rectangle((185, 54, 295, 94), fill="#303848")
        d.rectangle((135, 245, 345, 309), fill="white")
    elif kind == "Headphones":
        d.arc((60, 68, 420, 422), 180, 360, blue, 32)
        for x in [56, 330]:
            d.rounded_rectangle(
                (x, 224, x + 92, 365), 24, fill="#303848", outline=blue, width=15
            )
    elif kind == "Backpack":
        d.ellipse((173, 52, 305, 180), outline="#303848", width=18)
        d.rounded_rectangle((103, 100, 377, 400), 70, fill=blue)
        d.rounded_rectangle((130, 225, 350, 380), 35, fill="#4568ff")
        d.line((150, 255, 330, 255), fill="white", width=7)
    elif kind == "Notebook":
        d.rounded_rectangle((117, 73, 359, 410), 13, fill=blue)
        for y in range(96, 400, 29):
            d.line((99, y, 138, y), fill="#303848", width=9)
        d.rectangle((177, 130, 300, 183), fill="white")
    else:
        raise ValueError
    out = io.BytesIO()
    im.save(out, "PNG")
    return out.getvalue()


if __name__ == "__main__":
    from scripts.verify_lmstudio import probe

    probe(fixture())

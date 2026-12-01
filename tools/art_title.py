"""Gold display lettering for covers: a medieval face with a gold gradient, dark outline, shadow and a faint glow."""
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

FONT = "/System/Library/Fonts/Supplemental/Luminari.ttf"
GOLD_LIGHT = (255, 232, 168)
GOLD_DARK = (176, 118, 40)
OUTLINE = (30, 18, 8)


def _fit(text, size, max_width):
    while size > 20:
        font = ImageFont.truetype(FONT, size)
        if font.getlength(text) <= max_width:
            return font
        size -= 4
    return ImageFont.truetype(FONT, size)


def draw_title(canvas, text, centre, size, max_width=None):
    """Draws text centred on centre (x, y) into the RGB canvas, shrinking it to max_width if given."""
    font = _fit(text, size, max_width or canvas.size[0])
    width, height = canvas.size
    stroke = max(3, font.size // 22)

    def mask(extra=0):
        image = Image.new("L", (width, height), 0)
        ImageDraw.Draw(image).text(centre, text, font=font, fill=255, anchor="mm", stroke_width=stroke + extra, stroke_fill=255)
        return image

    fill_mask = Image.new("L", (width, height), 0)
    ImageDraw.Draw(fill_mask).text(centre, text, font=font, fill=255, anchor="mm")
    outline_mask = mask()
    # A soft warm glow behind the letters, then a drop shadow.
    glow = mask(stroke * 3).filter(ImageFilter.GaussianBlur(font.size // 5))
    canvas.paste(Image.new("RGB", canvas.size, (255, 170, 60)), (0, 0), glow.point(lambda v: v * 90 // 255))
    shadow = ImageChops.offset(outline_mask, stroke, stroke * 2).filter(ImageFilter.GaussianBlur(stroke))
    canvas.paste(Image.new("RGB", canvas.size, (0, 0, 0)), (0, 0), shadow.point(lambda v: v * 200 // 255))
    canvas.paste(Image.new("RGB", canvas.size, OUTLINE), (0, 0), outline_mask)
    # Gold gradient from light at the top of the letters to dark at the bottom.
    box = fill_mask.getbbox() or (0, 0, width, height)
    gradient = Image.new("RGB", canvas.size)
    draw = ImageDraw.Draw(gradient)
    for y in range(box[1], box[3] + 1):
        t = (y - box[1]) / max(1, box[3] - box[1])
        colour = tuple(round(a + (b - a) * t) for a, b in zip(GOLD_LIGHT, GOLD_DARK))
        draw.line([(box[0], y), (box[2], y)], fill=colour)
    canvas.paste(gradient, (0, 0), fill_mask)
    # A thin highlight along the top edge of each stroke.
    highlight = ImageChops.subtract(fill_mask, ImageChops.offset(fill_mask, 0, max(1, stroke // 2)))
    canvas.paste(Image.new("RGB", canvas.size, (255, 248, 220)), (0, 0), highlight.point(lambda v: v * 160 // 255))
    return canvas

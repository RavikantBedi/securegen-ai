"""Only fixed, synthetic drawings are rendered as SVG. The API rejects SVG uploads."""

import pyvips as vips

SHAPES = {
    "Coffee mug": '<ellipse cx="341" cy="252" rx="77" ry="73" stroke="#2249ce" stroke-width="27" fill="none"/><rect x="93" y="120" width="242" height="260" rx="35"/><ellipse cx="214" cy="125" rx="121" ry="30" fill="#312022" stroke="#5e91ff" stroke-width="10"/>',
    "Water bottle": '<rect x="180" y="72" width="120" height="92" rx="20"/><rect x="135" y="143" width="210" height="283" rx="60"/><rect x="185" y="54" width="110" height="40" fill="#303848"/><rect x="135" y="245" width="210" height="64" fill="white"/>',
    "Headphones": '<path d="M60 245 A180 177 0 0 1 420 245" fill="none" stroke="#2249ce" stroke-width="32"/>'
    + "".join(
        f'<rect x="{x}" y="224" width="92" height="141" rx="24" fill="#303848" stroke="#2249ce" stroke-width="15"/>'
        for x in (56, 330)
    ),
    "Backpack": '<ellipse cx="239" cy="116" rx="66" ry="64" stroke="#303848" stroke-width="18" fill="none"/><rect x="103" y="100" width="274" height="300" rx="70"/><rect x="130" y="225" width="220" height="155" rx="35" fill="#4568ff"/><path d="M150 255H330" stroke="white" stroke-width="7"/>',
    "Notebook": '<rect x="117" y="73" width="242" height="337" rx="13"/><rect x="177" y="130" width="123" height="53" fill="white"/>'
    + "".join(
        f'<path d="M99 {y}H138" stroke="#303848" stroke-width="9"/>'
        for y in range(96, 400, 29)
    ),
}


def fixture(kind="Coffee mug"):
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" width="480" height="480" fill="#2249ce"><rect width="480" height="480" fill="#fffaf0"/>{SHAPES[kind]}</svg>'
    return vips.Image.svgload_buffer(svg.encode()).pngsave_buffer()


if __name__ == "__main__":
    from scripts.verify_lmstudio import probe

    probe(fixture())

# -*- coding: utf-8 -*-
"""画风 → 英文风格特征串 + 底模选择。

设计原则（实测得出）：
1. 风格特征必须放在提示词最前，且是"看得见的画法"，不能只写风格名；
2. 场景只留一句短语，放在末尾，长度不超过风格串的 1/3；
3. 写实类底模 RealVisXL 只在摄影/电影/三维/写实 CGI 风格上使用，其余用 sd_xl_base / Illustrious；
4. 提示词里显式写 no photograph / artwork，负面词同时压 photo。

返回 (traits_en, ckpt, is_photo)
"""

BASE = "sd_xl_base_1.0.safetensors"
ANIME = "Illustrious-XL-v2.0.safetensors"
PHOTO = "RealVisXL_V5.0_fp16.safetensors"

# 优先规则：这些名字里含有更泛的关键词（expressionism / pattern / painting），必须先命中
PRIORITY = [
    ("abstract expressionism|action painting|color field|colour field|tachisme|art informel",
     "huge gestural abstraction, thick impasto ridges, dripped and poured paint, all-over field, no subject",
     BASE, 0),
    ("op art|optical art", "high-contrast vibrating parallel lines, moire interference, black and white", BASE, 0),
    ("egg tempera|tempera", "tempera on gesso panel, fine hatching strokes, chalky matte pigment, gold leaf accents, "
                            "cracked varnish", BASE, 0),
    ("early christian", "catacomb wall painting, flat frontal figures, gold halo disc, faded fresco pigment, "
                        "arched niche", BASE, 0),
    ("yangshao|painted pottery|彩陶", "Neolithic painted pottery, black and red geometric swirls on burnished "
                                      "earthenware, hand-built vessel", BASE, 0),
    ("fayum|mummy portrait|法尤姆", "painted encaustic portrait on a wood panel, wax sheen, Roman-Egyptian "
                                   "hairstyle, direct gaze, cracked surface, gold leaf border", BASE, 0),
    ("fresco|ceiling fresco|quadratura|trompe", "wall fresco filling the frame, plaster ground, mineral pigment, "
                                               "architectural illusion", BASE, 0),
    ("ukiyo-e|ukiyoe", "woodblock print, black keyblock outline, flat colour, bokashi gradient, paper grain", BASE, 0),
]

# (关键词, 特征串, 底模, 是否写实)
R = PRIORITY + [
    # —— 史前与古代 ——
    ("cave|paleolithic|lasaux|lascaux|altamira|chauvet", "ochre and charcoal pigment on rough limestone, hand stencils, crude animal silhouettes, mineral grain", BASE, 0),
    ("petroglyph|neolithic|megalithic", "pecked and carved rock surface, incised geometric lines, weathered stone", BASE, 0),
    ("san rock art|bushman", "fine brush painting on rock shelter, red ochre human figures, eland antelope", BASE, 0),
    ("dot painting|aboriginal", "dense concentric dots, earth ochre and white, aerial map-like pattern, no perspective", BASE, 0),
    ("x-ray style", "cross-section skeleton visible through the animal body, fine hatching, ochre on bark", BASE, 0),
    ("pictograph", "painted pictograph on stone, flat red and black symbols, worn surface", BASE, 0),
    ("nazca", "huge geoglyph lines seen from above, pale desert ground, simplified animal figure", BASE, 0),
    ("egyptian|amarna|fayum", "flat profile figures, strict register bands, ochre and lapis palette, hieroglyph border", BASE, 0),
    ("mesopotamian|assyrian", "low stone relief, cuneiform border, stiff profile figures, chisel carving", BASE, 0),
    ("minoan|mycenaean|etruscan|roman fresco|pompeian", "fresco on plaster, faded earth pigment, flowing contour line, ancient wall damage", BASE, 0),
    ("black-figure", "black glaze figures on terracotta, incised detail lines, orange clay ground", BASE, 0),
    ("red-figure|lekythos", "terracotta ground with reserved figures, fine black glaze lines", BASE, 0),
    ("hellenistic|sculpture", "carved marble surface, raking light, chisel and drill marks, patina", BASE, 0),
    ("mosaic", "small square tesserae, visible grout grid, limited palette, gold ground", BASE, 0),
    ("coptic|textile pattern|knotwork|interlace|viking", "interlaced flat pattern, woven texture, symmetrical knotwork, earth dyes", BASE, 0),
    ("illumination|manuscript|carolingian|ottonian|anglo-saxon", "gold leaf on vellum, flat medieval perspective, decorated initial, red and blue rubrication", BASE, 0),
    # —— 欧洲绘画史 ——
    ("early christian", "catacomb fresco flatness, gold halo, frontal iconic pose, faded pigment", BASE, 0),
    ("romanesque", "heavy outlines, distorted expressive anatomy, muted earth palette, fresco wall", BASE, 0),
    ("gothic", "pointed arch tracery, stained glass jewel tones, elongated figures, gold ground", BASE, 0),
    ("sienese|florentine|early netherlandish|northern renaissance", "egg tempera panel, sharp linear detail, gold ground, cool north light", BASE, 0),
    ("renaissance|venetian", "oil on canvas, sfumato, aerial perspective, warm glaze layers", BASE, 0),
    ("mannerism", "elongated twisted figures, acid palette, unstable space, porcelain skin", BASE, 0),
    ("baroque|caravaggisti|golden age|bodeg", "chiaroscuro, single hard light source, deep shadow, heavy drapery", BASE, 0),
    ("academicism|neoclassicism|nazarene", "smooth invisible brushwork, idealised anatomy, cool marble palette, strict contour", BASE, 0),
    ("rococo", "pastel palette, frothy curls, gilded ornament, soft diffused light", BASE, 0),
    ("romanticism|victorian|pre-raphaelite|orientalism", "rich glazed colour, dramatic sky, literary staging, crisp detail", BASE, 0),
    ("vanitas|genre painting", "dark interior, single window light, still-life props, varnished surface", BASE, 0),
    # —— 19 世纪 ——
    ("impressionism", "broken visible brushstrokes, coloured shadows, plein-air light, no black", BASE, 0),
    ("post-impressionism|pointillism|divisionism", "separated dabs of pure colour, structural stroke, heightened contour", BASE, 0),
    ("symbolism|nabis", "flat decorative colour areas, dreamlike symbol, arabesque line", BASE, 0),
    ("art nouveau|arts and crafts|japonisme", "whiplash organic line, flat ornament border, muted decorative palette", BASE, 0),
    ("realism|naturalism|hudson river|luminism|tonalism", "observational realism, atmospheric haze, restrained earth palette", BASE, 0),
    ("daguerreotype|calotype|pictorialism|early photo", "sepia silver print, soft focus, period grain, vignetted edges", PHOTO, 1),
    ("academic salon|salon", "high finish, mythological staging, invisible brushwork", BASE, 0),
    # —— 现代主义 ——
    ("fauvism", "unmixed saturated colour, loose outline, non-natural hue", BASE, 0),
    ("cubism|orphism|rayonism|vorticism", "faceted planes, multiple viewpoints, muted analytic palette, collapsed space", BASE, 0),
    ("futurism", "fractured motion lines, repeated forms, dynamic diagonal", BASE, 0),
    ("expressionism|brücke|blaue reiter", "violent distortion, harsh contour, acid colour, rough impasto", BASE, 0),
    ("suprematism|constructivism|de stijl|bauhaus", "pure geometric primaries, black and white, asymmetric grid, no texture", BASE, 0),
    ("dada", "collage scraps, photomontage fragments, absurd typographic clash", BASE, 0),
    ("surrealism|magic realism", "impossible juxtaposition, hyper-clear rendering, dream light, deep horizon", BASE, 0),
    ("art deco", "stepped symmetry, metallic gold line, lacquer flatness, geometric fan motif", BASE, 0),
    ("precisionism|harlem renaissance|muralism|russian avant", "hard-edged industrial forms, smooth planes, poster clarity", BASE, 0),
    # —— 战后 ——
    ("abstract expressionism|color field|action painting", "large gestural field, dripping paint, all-over composition, no subject", BASE, 0),
    ("pop art", "halftone dots, flat commercial colour, screenprint misregistration, bold outline", BASE, 0),
    ("op art", "high-contrast optical vibration, warped parallel lines, black and white", BASE, 0),
    ("minimalism|conceptual|fluxus|happenings|performance|land art|arte povera", "reductive single form, industrial material, neutral wall, no illusion", BASE, 0),
    ("photorealism|hyperrealism", "photographic sharpness, glossy surface, extreme detail, neutral light", PHOTO, 1),
    ("pattern and decoration|memphis", "bright clashing pattern, laminate colour blocks, playful geometry", BASE, 0),
    ("graffiti|street art|stencil", "spray can edges, drips, wall texture, thick marker outline", BASE, 0),
    # —— 当代 ——
    ("neo-expressionism|transavantgarde", "raw slashed brushwork, hot palette, figurative fragment", BASE, 0),
    ("yba|relational|installation|video art", "gallery installation, cold white space, conceptual object", PHOTO, 1),
    ("post-internet|digital art|glitch|generative|nft", "digital pixels, datamosh artifacts, screen glow, algorithmic pattern", BASE, 0),
    # —— 中国 ——
    ("水墨|ink wash|shuimo", "wet ink wash on xuan paper, flying-white brush, vast empty space, monochrome", BASE, 0),
    ("工笔|gongbi", "fine even outline, mineral pigment layers, silk ground, precise detail", BASE, 0),
    ("写意|xieyi", "single loaded brush stroke, loose splash ink, calligraphic rhythm", BASE, 0),
    ("青绿|blue-green landscape", "azurite blue and malachite green, gold outline, layered mountain", BASE, 0),
    ("敦煌|dunhuang", "cave mural mineral pigment, oxidised flesh tone, flying apsara line", BASE, 0),
    ("年画|new year print", "woodblock folk print, flat bright colour, heavy black keyline, auspicious motif", BASE, 0),
    ("画像砖|汉画|relief brick", "stamped clay brick relief, flat silhouette, incised ground lines", BASE, 0),
    ("剪纸|papercut|皮影|shadow puppet", "cut paper silhouette, pierced detail, translucent colour, hard edge", BASE, 0),
    ("刺绣|embroidery|silk|brocade|缂丝", "satin stitch texture, silk sheen, dense floral field", BASE, 0),
    ("瓷器|porcelain|青花|celadon|cloisonn|景泰蓝|漆器|lacquer", "glazed ceramic surface, underglaze cobalt line, crackle and gold rim", BASE, 0),
    ("唐卡|thangka", "mineral pigment on cotton, gold outline, dense iconographic grid, flat figure", BASE, 0),
    ("宣传画|propaganda|年历|月历牌", "flat poster colour, heroic low angle, bold slogan space, airbrush smoothness", BASE, 0),
    # —— 日本 ——
    ("浮世绘|ukiyo", "woodblock print, black keyblock outline, flat colour, bokashi sky gradient, visible paper grain", BASE, 0),
    ("琳派|rimpa", "gold leaf ground, tarashikomi pooling ink, decorative seasonal motif", BASE, 0),
    ("狩野|kano", "monumental ink and gold screen, strong contour, empty gold field", BASE, 0),
    ("漫画|manga|comic", "black ink line art, screentone shading, speed lines, panel gutter", ANIME, 0),
    ("赛璐璐|cel|anime|animation", "cel shading, flat colour with hard shadow edge, clean lineart, anime key visual", ANIME, 0),
    ("galgame|visual novel|bishoujo", "soft gradient shading, glossy highlight, delicate lineart, character focus", ANIME, 0),
    # —— 动画与漫画（通用）——
    ("cartoon|caricature|rubber hose|golden age animation", "rounded rubbery shapes, thick uniform outline, flat colour, exaggerated proportion", ANIME, 0),
    ("disney|storybook|children", "rounded appealing shapes, warm palette, soft painterly background", ANIME, 0),
    ("webtoon|manhwa|manhua", "vertical scroll framing, clean digital lineart, soft cel shading", ANIME, 0),
    ("chibi|super deformed|sd", "tiny body oversized head, simple shapes, bright flat colour", ANIME, 0),
    ("mecha|robot|机甲", "hard-surface mechanical plating, panel lines, metallic specular, dynamic pose", ANIME, 0),
    ("superhero|american comic", "bold ink outline, flat primary colour, halftone dot shading, dynamic foreshortening", BASE, 0),
    ("noir comic|sin city|ligne claire", "high-contrast black and white, hard shadow shapes, clean uniform line", BASE, 0),
    ("underground comix|alternative comic", "scratchy nib line, off-register colour, hand-lettered text", BASE, 0),
    # —— 三维与游戏 ——
    ("pbr|photoreal render|unreal|3d render|cgi", "physically based materials, ray-traced reflection, subsurface scattering, cinematic render", PHOTO, 1),
    ("low poly|lowpoly", "flat-shaded polygons, visible facets, limited palette, geometric silhouette", BASE, 0),
    ("voxel|pixel art|pixel", "visible square pixels, limited indexed palette, hard aliased edge", BASE, 0),
    ("isometric|等距", "isometric projection, clean vector shapes, even ambient light", BASE, 0),
    ("stylized|handpainted|world of warcraft|moba", "hand-painted texture, exaggerated proportion, saturated rim light", BASE, 0),
    ("retro 3d|ps1|ps2|low fidelity 3d", "low resolution texture, vertex wobble, dithering, period render artifact", BASE, 0),
    # —— 设计与印刷 ——
    ("bauhaus poster|swiss|international typographic|grid", "flush-left sans-serif type, strict grid, generous white space, two-colour print", BASE, 0),
    ("psychedelic|acid|60s poster", "melting lettering, vibrating complementary colour, liquid swirl", BASE, 0),
    ("screenprint|risograph|letterpress|woodcut print|lino", "ink misregistration, visible dot and grain, limited spot colour, paper bite", BASE, 0),
    ("vintage advertising|mid-century|retro packaging", "flat spot colour, hand-lettered headline, print halftone, aged paper", BASE, 0),
    ("brutalist web|swiss punk|anti-design", "raw default type, exposed grid, harsh contrast, unstyled element", BASE, 0),
    ("corporate memphis|flat design|material design", "flat vector shapes, soft shadow, pastel accent, rounded icon", BASE, 0),
    ("engraving|etching|lithograph|aquatint|mezzotint", "fine cross-hatched burin line, plate mark, ink bite texture, monochrome", BASE, 0),
    # —— 摄影 / 电影 ——
    ("photograph|photography|portrait photo|street photo|documentary", "camera photograph, natural optics, film grain, true-to-life colour", PHOTO, 1),
    ("film still|cinematic|movie|anamorphic|technicolor", "cinematic frame, anamorphic flare, film grade, shallow depth of field", PHOTO, 1),
    ("polaroid|instant film|disposable|35mm film|medium format", "instant film border, colour shift, soft vignette, chemical blotch", PHOTO, 1),
    ("infrared|cyanotype|tintype|wet plate", "alternative process, monochrome emulsion, period artifact", PHOTO, 1),
    ("drone|aerial photo|卫星", "aerial viewpoint, top-down geometry, atmospheric haze", PHOTO, 1),
    # —— 网络美学与亚文化 ——
    ("vaporwave", "pink and cyan gradient, roman bust, grid horizon, VHS scanline, kanji overlay", BASE, 0),
    ("cyberpunk|synthwave|outrun", "neon magenta and cyan, wet asphalt reflection, chrome edge, night haze", BASE, 0),
    ("steampunk|dieselpunk|clockpunk", "brass and copper fittings, rivets, steam, sepia patina", BASE, 0),
    ("cottagecore|dark academia|goblincore|fairycore", "muted nostalgic palette, soft grain, handmade texture, intimate framing", BASE, 0),
    ("weirdcore|dreamcore|liminal", "empty liminal space, wrong perspective, flash photo, uncanny flatness", BASE, 0),
    ("glitch art|datamosh|vhs|scanline|crt", "signal corruption, chromatic aberration, tape dropout, pixel smear", BASE, 0),
    ("y2k|frutiger aero|webcore|chrome", "glossy chrome gradient, lens flare, translucent plastic, early-2000s interface", BASE, 0),
    ("anime aesthetic|aesthetic|lo-fi", "soft grain, pastel haze, nostalgic light leak", BASE, 0),
    # —— 手绘媒材与工艺 ——
    ("watercolour|watercolor|gouache|ink|马克笔|marker|彩铅|colored pencil|pastel|charcoal|炭笔|graphite|铅笔|pen and ink|钢笔", "visible paper tooth, wet edge bloom, layered transparent wash, hand-drawn line", BASE, 0),
    ("oil painting|acrylic|impasto|oil on canvas", "thick impasto ridges, visible bristle marks, canvas weave, varnish gloss", BASE, 0),
    ("gouache|poster colour|tempera", "opaque matte pigment, flat even coverage, chalky surface", BASE, 0),
    ("collage|mixed media|scrapbook|拼贴", "torn paper edges, layered cut shapes, glue stain, printed fragment", BASE, 0),
    ("clay|stop motion|plasticine|黏土|毛毡|felt|wool|纸雕|papercraft|origami|折纸|木偶|puppet", "handmade craft object, visible material fibre, thumbprint and seam, tabletop light", PHOTO, 0),
    ("sand|salt|coffee|smoke|fire|light painting", "ephemeral material texture, granular edge, single continuous gesture", BASE, 0),
    # —— 实验与抽象 ——
    ("abstract|non-representational|geometric abstraction|color field|monochrome", "non-representational shapes, flat colour field, edge tension, no subject", BASE, 0),
    ("op art|moire|kinetic", "optical interference pattern, moire banding, high contrast", BASE, 0),
    ("automatic|drip|pour|action|gestural", "chance-based mark, poured and dripped paint, all-over field", BASE, 0),
    ("asmr|satisfying|fluid art|marble|ink drop", "fluid marbling swirl, high gloss, macro detail", PHOTO, 0),
]


import re as _re


def _hit(k, s):
    """ASCII 关键词按整词匹配，避免 chrome 命中 monochrome 这类误判"""
    k = k.strip().lower()
    if not k:
        return False
    if k.isascii():
        return _re.search(r'(?<![a-z0-9])' + _re.escape(k) + r'(?![a-z0-9])', s) is not None
    return k in s


def look(cn, en):
    import 风格补充 as _EX
    s = ('%s %s' % (cn, en)).lower()
    for kw, traits, ckpt, photo in list(_EX.EXTRA) + list(R):
        for k in kw.split('|'):
            if _hit(k, s):
                return traits, ckpt, photo
    return '', BASE, 0


GROUP_DEFAULT = {
    '史前与古代': ("ancient pigment on wall or clay, flat figures, earth ochre palette, "
                   "hand-made surface, %s", BASE, 0),
    '中世纪至 18 世纪欧洲': ("old master handling, glazed layered paint, period palette, aged varnish, %s", BASE, 0),
    '19 世纪': ("19th century oil painting handling, visible brushwork, period palette, canvas texture, %s", BASE, 0),
    '现代主义 1900–1945': ("early modernist handling, simplified form, period palette, flat plane, %s", BASE, 0),
    '战后 1945–1980': ("post-war handling, mid-century palette, experimental surface, %s", BASE, 0),
    '当代 1980 至今': ("contemporary handling, mixed media surface, gallery finish, %s", BASE, 0),
    '中国': ("Chinese brushwork, xuan paper or silk ground, mineral and ink pigment, %s", BASE, 0),
    '日本': ("Japanese flat colour handling, decorative composition, visible paper grain, %s", BASE, 0),
    '亚洲其他、中东、非洲、拉美、大洋洲': ("regional traditional pigment and pattern handling, hand-made surface, %s", BASE, 0),
    '动画与漫画': ("cel or ink lineart handling, flat colour fill, clean contour, %s", ANIME, 0),
    '三维与游戏': ("real-time render look, stylised material, clean geometry, %s", BASE, 0),
    '设计与印刷': ("print production look, spot colour, paper and ink texture, %s", BASE, 0),
    '摄影': ("camera photograph, natural optics, film grain, true-to-life colour, %s", PHOTO, 1),
    '电影': ("cinematic frame, film grade, shallow depth of field, %s", PHOTO, 1),
    '网络美学与亚文化': ("digital screen aesthetic, compressed artifact, screen glow, %s", BASE, 0),
    '手绘媒材与工艺': ("handmade medium texture, visible tool marks, paper or craft surface, %s", BASE, 0),
    '实验与抽象': ("non-representational experiment, process-driven mark, %s", BASE, 0),
}


SCENE = ('scene: a single hooded figure standing on flat open ground, low horizon, dusk sky, '
         'no buildings, no roofs')
SCENE_TEXT = ('a single hooded figure standing on flat open ground, low horizon, dusk sky, '
              'no buildings, no roofs')

# 载体：同一条风格，装在不同"画面载体"上才成立。抽象/图案/器物/书页/漫画格/海报必须换载体，
# 否则真实场景会把风格压成照片（实测：抽象表现主义出成写实院落）。
CARRIER = [
    ("abstract|non-representational|color field|op art|minimal|geometric|suprematism|de stijl|"
     "constructivism|drip|pour|gestural|moire|kinetic|monochrome|hard-edge|colour field",
     "full-frame non-representational composition, edge-to-edge paint, no scene, no figures, no architecture", 0),
    ("cave painting|rock art|岩画|洞穴壁画|壁画|fresco|mural|wall painting|catacomb|tomb|pompeian|"
     "cave|lasaux|lascaux|altamira|chauvet",
     "the entire frame is the painted wall surface itself, edge to edge, no room, no door, no window, "
     "no real architecture, no real people; the painting depicts", 1),
    ("mosaic|镶嵌", "the entire frame is the mosaic surface itself, tesserae edge to edge, no room; "
                    "the mosaic depicts", 1),
    ("pottery|ceramic|porcelain|vase|terracotta|lekythos|青花|彩陶|陶|瓷|釉",
     "a single ceramic vessel on a neutral studio background, the style applied as its painted decoration, "
     "soft studio light, no landscape", 0),
    ("mummy portrait|fayum|portrait panel|木乃伊肖像|肖像",
     "a framed painted portrait panel filling the frame, head and shoulders, cracked encaustic surface", 0),
    ("knotwork|interlace|textile|ornament|tile|wallpaper|seamless|pattern|纹样|图案|点画|印花|锦|结纹",
     "a large flat panel filled edge to edge with the repeating pattern, evenly lit, no perspective, "
     "no scene", 0),
    ("tempera|panel painting|oil on panel|wood panel",
     "a painted wooden panel filling the frame, gilded frame edge, visible craquelure and brush hatching", 1),
    ("manuscript|illumination|handscroll|scroll|gospel|book of hours|册页|手抄本|经卷",
     "an open manuscript page filling the frame, vellum and pigment texture, gold leaf, no landscape", 0),
    ("comic|manga|panel|cartoon|anime|cel|webtoon|manhwa|manhua|superhero|fumetti",
     "a single comic panel filling the frame, one character in the scene, empty space for a speech balloon", 1),
    ("poster|typographic|layout|版式|type|grid|swiss|bauhaus|advertising|封面",
     "a printed poster layout filling the frame, headline block, visible paper and ink grain", 0),
    ("photograph|photography|photo-secession|daguerreotype|tintype|film still|cinema|movie|35mm|polaroid|"
     "documentary|aerial|drone|direct photography|straight photography",
     "the scene photographed with period optics", 1),
    ("relief|carving|sculpture|petroglyph|stela|石雕|浮雕|塑",
     "a carved stone panel filling the frame, raking light across the chisel marks, shallow depth", 1),
]


def carrier(cn, en):
    """返回 (载体前导串, 是否把统一场景接在后面)"""
    s = ('%s %s' % (cn, en)).lower()
    for kw, lead, keep in CARRIER:
        for k in kw.split('|'):
            if k.strip() and k.strip() in s:
                return lead, keep
    return 'scene:', 1


# 单条修正：批01 审查判废的条目，直接给全套（特征串 / 载体 / 是否接统一内容 / 底模）
ITEM_FIX = {
    '拉斯科式': ("black charcoal and red ochre bison, horses and aurochs painted on pale limestone, "
                 "flat silhouette, blown pigment, no landscape detail",
                 "the entire frame is the limestone cave wall covered edge to edge with painted animals, "
                 "no sky, no ground line, no person", 0, BASE),
    '北美印第安 pictograph': ("flat red, white and black painted symbols on rock, hand prints, zigzag lines, "
                              "lizard and stick figures, weathered sandstone",
                              "the entire frame is the painted rock surface with symbols, edge to edge, "
                              "no figure in the round, no landscape", 0, BASE),
    '克里特米诺斯壁画': ("flat profile figure with dark curling hair, ochre and lapis blue on wet plaster, "
                         "fluid contour, no shading, plaster damage",
                         "the entire frame is the painted plaster wall, the fresco depicts", 1, BASE),
    '伊特鲁里亚壁画': ("flat wall painting, dark red and black figures, lively gesture, faded plaster ground",
                       "the entire frame is the painted tomb wall, the fresco depicts", 1, BASE),
    '古罗马壁画': ("illusionistic wall painting, Pompeiian red ground, painted panels and garlands, "
                   "trompe-l'oeil architecture, fresco plaster",
                   "the entire frame is the painted wall itself, no door, no window, the fresco depicts", 1, BASE),
    '庞贝四种风格': ("Pompeian wall painting, deep red and black fields, painted columns and stage sets, "
                     "illusionistic architecture, fresco plaster",
                     "the entire frame is the painted wall itself, no door, no window, the fresco depicts", 1, BASE),
}


# 画面载体（逐条题材表 题材表.py 里给的载体码 → 前导短语）
CAR2 = {
    'scene':   '',
    'wall':    'the entire frame is the painted wall surface itself, edge to edge, no room, no door, no window —',
    'flat':    'full-frame flat artwork, edge to edge, no perspective, no room —',
    'object':  'a single object on a plain neutral background, soft studio light —',
    'panel':   'a painted wooden panel filling the frame, visible craquelure and brush hatching —',
    'canvas':  'a canvas painting filling the frame, visible paint surface —',
    'page':    'an open printed page filling the frame, paper grain and margins —',
    'print':   'a vintage photographic print with a thin white border, paper fibre —',
    'figure':  'a single figure filling most of the frame on a plain backdrop —',
    'poster':  'a printed poster filling the frame, flat graphic layout, ink on paper —',
    'screen':  'a screen interface filling the frame, pixel-sharp elements, shallow glow —',
    'sheet':   'a design sheet page filling the frame with several panels and annotations —',
    'ceiling': 'a painted ceiling seen from directly below —',
}

NEG_ART = ("photo, photorealistic, 3d render, blurry, low quality, watermark, text, deformed, "
           "lone figure in a long dark coat, empty beige plain, generic courtyard, tourist snapshot")
NEG_PHOTO = ("blurry, low quality, watermark, text, deformed, cartoon, illustration, painting, "
             "lone figure in a long dark coat, empty beige plain")

# 逐条负面补充：少数条目需要额外压制模型的错误联想
ITEM_NEG = {
    820: "porcelain, blue-and-white ceramic, floral ornament, repeat pattern, motif",
    577: "colour swatch fans, pantone books, hands, desk, multicolour collage, paint blobs, splatter, chaos",
}


def build(cn, en, group='', idx=0):
    """返回 (英文提示词, 负面词, ckpt)；idx 为全局序号，用于取逐条题材"""
    import 风格增强 as EN
    import 题材表 as TT

    def subject_of():
        e = TT.T.get(idx)
        if e and e[0]:
            return e[0], e[1]
        return (EN.subject_for(group, idx) or SCENE_TEXT), 'scene'

    fix = ITEM_FIX.get(cn)
    if fix:
        traits, lead, keep, ckpt = fix
        if keep:
            subj, ck = subject_of()
            pre = CAR2.get(ck, '')
            lead = ('%s %s' % (lead, subj)) if not pre else ('%s %s; %s' % (lead, pre, subj))
        neg = NEG_ART
        tail = "flat painted surface, artwork not photograph, wide shot, high detail"
        return ('%s; %s (%s) style; %s; %s' % (traits, en, cn, lead, tail)), neg, ckpt
    traits, ckpt, photo = look(cn, en)
    if not traits:
        traits = EN.syn_traits(cn, en)
    if not traits:
        gd = GROUP_DEFAULT.get(group)
        if gd:
            traits = gd[0] % ('in the manner of %s (%s)' % (en, cn))
            ckpt, photo = gd[1], gd[2]
        else:
            traits = ('%s artwork, characteristic handling of %s, museum reproduction quality, '
                      'painterly surface' % (en, en))
    if photo:
        neg = NEG_PHOTO
        tail = "photographic light, wide shot, high detail"
    else:
        neg = NEG_ART
        tail = "flat painted surface, artwork not photograph, wide shot, high detail"
    subj, ck = subject_of()
    if ck == 'scene':
        lead = 'scene: %s' % subj
    else:
        lead = '%s %s' % (CAR2.get(ck, ''), subj)
    p = ('%s; %s (%s) style; %s; %s' % (traits, en, cn, lead, tail))
    if idx in ITEM_NEG:
        neg = '%s, %s' % (neg, ITEM_NEG[idx])
    return p, neg, ckpt

# ===== 改图批次负面补充 =====
ITEM_NEG.update({
    280: "abstract lattice, ornament tile, repeated geometric pattern",
    345: "great wave, hokusai, mount fuji, red sun",
    358: "line drawing, pencil sketch, blueprint, wireframe, blank page, storyboard sheet, model sheet, uncoloured, empty background, text only",
    359: "line drawing, pencil sketch, blueprint, wireframe, blank page, storyboard sheet, model sheet, uncoloured, empty background, text only",
    362: "line drawing, pencil sketch, blueprint, wireframe, blank page, storyboard sheet, model sheet, uncoloured, empty background, text only",
    382: "line drawing, pencil sketch, blueprint, wireframe, blank page, storyboard sheet, model sheet, uncoloured, empty background, text only",
    430: "line drawing, pencil sketch, blueprint, wireframe, blank page, storyboard sheet, model sheet, uncoloured, empty background, text only",
    431: "line drawing, pencil sketch, blueprint, wireframe, blank page, storyboard sheet, model sheet, uncoloured, empty background, text only",
    432: "line drawing, pencil sketch, blueprint, wireframe, blank page, storyboard sheet, model sheet, uncoloured, empty background, text only",
    433: "line drawing, pencil sketch, blueprint, wireframe, blank page, storyboard sheet, model sheet, uncoloured, empty background, text only",
    442: "line drawing, pencil sketch, blueprint, wireframe, blank page, storyboard sheet, model sheet, uncoloured, empty background, text only",
    446: "line drawing, pencil sketch, blueprint, wireframe, blank page, storyboard sheet, model sheet, uncoloured, empty background, text only",
    448: "line drawing, pencil sketch, blueprint, wireframe, blank page, storyboard sheet, model sheet, uncoloured, empty background, text only",
    450: "line drawing, pencil sketch, blueprint, wireframe, blank page, storyboard sheet, model sheet, uncoloured, empty background, text only",
    451: "line drawing, pencil sketch, blueprint, wireframe, blank page, storyboard sheet, model sheet, uncoloured, empty background, text only",
    452: "line drawing, pencil sketch, blueprint, wireframe, blank page, storyboard sheet, model sheet, uncoloured, empty background, text only",
    455: "line drawing, pencil sketch, blueprint, wireframe, blank page, storyboard sheet, model sheet, uncoloured, empty background, text only",
    456: "line drawing, pencil sketch, blueprint, wireframe, blank page, storyboard sheet, model sheet, uncoloured, empty background, text only",
    457: "line drawing, pencil sketch, blueprint, wireframe, blank page, storyboard sheet, model sheet, uncoloured, empty background, text only",
    458: "line drawing, pencil sketch, blueprint, wireframe, blank page, storyboard sheet, model sheet, uncoloured, empty background, text only",
    461: "line drawing, pencil sketch, blueprint, wireframe, blank page, storyboard sheet, model sheet, uncoloured, empty background, text only",
    462: "line drawing, pencil sketch, blueprint, wireframe, blank page, storyboard sheet, model sheet, uncoloured, empty background, text only",
    463: "line drawing, pencil sketch, blueprint, wireframe, blank page, storyboard sheet, model sheet, uncoloured, empty background, text only",
    470: "line drawing, pencil sketch, blueprint, wireframe, blank page, storyboard sheet, model sheet, uncoloured, empty background, text only",
    471: "line drawing, pencil sketch, blueprint, wireframe, blank page, storyboard sheet, model sheet, uncoloured, empty background, text only",
    472: "line drawing, pencil sketch, blueprint, wireframe, blank page, storyboard sheet, model sheet, uncoloured, empty background, text only",
    479: "line drawing, pencil sketch, blueprint, wireframe, blank page, storyboard sheet, model sheet, uncoloured, empty background, text only",
    480: "line drawing, pencil sketch, blueprint, wireframe, blank page, storyboard sheet, model sheet, uncoloured, empty background, text only",
    481: "line drawing, pencil sketch, blueprint, wireframe, blank page, storyboard sheet, model sheet, uncoloured, empty background, text only",
    489: "line drawing, pencil sketch, blueprint, wireframe, blank page, storyboard sheet, model sheet, uncoloured, empty background, text only",
    510: "line drawing, pencil sketch, blueprint, wireframe, blank page, storyboard sheet, model sheet, uncoloured, empty background, text only",
    518: "line drawing, pencil sketch, blueprint, wireframe, blank page, storyboard sheet, model sheet, uncoloured, empty background, text only",
    552: "woodblock landscape, mount fuji, floral porcelain",
    572: "blue-and-white porcelain, floral pattern, vase",
    576: "geometric line lattice, pattern swatch, text columns",
    820: "car, automobile, vehicle, sketch, wireframe",
})

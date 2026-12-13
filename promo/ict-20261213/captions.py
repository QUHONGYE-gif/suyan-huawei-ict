"""Deliberate line breaks for longer narration, shared by the canvas and SRT."""
def captions(text):
    text = text.rstrip("。")
    for boundary in ("2024年，", "再写出序列，", "科学中间结果，", "来历可能不同。", "骨架可以沿用，",
                     "解释区别。", "数据库记录索引，", "电表数据为例，", "直接复用汇总，"):
        if boundary in text:
            cut = text.index(boundary) + len(boundary)
            return [text[:cut], text[cut:]]
    return [text]

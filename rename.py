import re

def fix_href_trailing_slash(html):
    # Replace href values that end in a /
    return re.sub(r'href="([^"]+?)/"', r'href="\1"', html)

# Example usage
with open("test.html", "r", encoding="utf-8") as f:
    html = f.read()

fixed_html = fix_href_trailing_slash(html)

with open("template_fixed.html", "w", encoding="utf-8") as f:
    f.write(fixed_html)

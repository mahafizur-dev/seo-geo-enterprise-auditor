import xml.etree.ElementTree as ET
def analyze_sitemap(xml_text:str)->dict:
    root=ET.fromstring(xml_text); name=root.tag.split("}")[-1].lower()
    if name=="urlset":return {"valid_xml":True,"root":name,"url_count":len(root.findall('.//{*}url'))}
    if name=="sitemapindex":return {"valid_xml":True,"root":name,"sitemap_count":len(root.findall('.//{*}sitemap'))}
    return {"valid_xml":True,"root":name,"warning":"Unexpected sitemap root element."}

def analyze_performance_signals(data:dict)->dict:
    # No synthetic performance score: lab/field metrics require browser or CrUX/PSI data.
    return {"content_type":data.get("content_type",""),"html_only_audit":True,"core_web_vitals":"Not measured: requires field data (CrUX) or a browser/Lighthouse run.","image_count":data.get("total_images",0)}

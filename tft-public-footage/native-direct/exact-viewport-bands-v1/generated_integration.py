"""Optional dedicated-worker integration test; requires pre-existing local model prerequisites."""
from PIL import Image
from viewport_bands import paired

def main():
    old,new=paired()
    def sig(z):return {k:v for k,v in z.items() if k!="elapsed_ms"}
    fixture=Image.new('RGB',(2560,1440))
    fixture.paste((107,125,93),(320,180,2240,1260))
    cases=[
        (fixture,None,"symmetric_uniform_matte_viewport"),
        (fixture,[320,180,2240,1260],"declared_source_viewport_not_automatic"),
        (fixture,[0,0,400,400],"invalid_declared_complete_high_quality_viewport"),
        (Image.new('RGB',(1280,720),(126,96,58)),None,"complete_source_raster_aspect"),
        (Image.new('RGB',(640,360)),None,"source_raster_outside_high_quality_bounds"),
        (Image.new('L',(2560,1440),140),None,"complete_source_raster_aspect"),
    ]
    for image,declared,reason in cases:
        x=sig(old(image,declared));y=sig(new(image,declared))
        assert x==y and x['source_route']['reason']==reason
    print('Generated dedicated-worker integration: 6/6 exact full-record fallback/route parity.')
if __name__=='__main__':main()

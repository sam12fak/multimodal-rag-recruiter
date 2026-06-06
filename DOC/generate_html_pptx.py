import asyncio
import os
from io import BytesIO
from playwright.async_api import async_playwright
from pptx import Presentation
from pptx.util import Inches

async def build_presentation():
    html_path = os.path.abspath(r"C:\Users\vijay\OneDrive\Documents\HITS\DOC\CHARTS\presentation-slides.html")
    pptx_path = os.path.abspath(r"C:\Users\vijay\OneDrive\Documents\HITS\DOC\AI_HR_Suite_HTML_Render.pptx")
    
    # Create the PPTX and set to 16:9 ratio
    prs = Presentation()
    prs.slide_width = Inches(13.33333333)
    prs.slide_height = Inches(7.5)
    blank_slide_layout = prs.slide_layouts[6]
    
    print("Launching Chromium...")
    async with async_playwright() as p:
        browser = await p.chromium.launch(args=["--force-device-scale-factor=1"])
        context = await browser.new_context(viewport={"width": 1920, "height": 1080})
        page = await context.new_page()
        
        # We navigate and wait for fonts/animations
        print(f"Opening {html_path}...")
        await page.goto(f"file:///{html_path}", wait_until="networkidle")
        await page.evaluate("document.fonts.ready")
        
        # To get the best screenshot without overlap or clipping, let's remove the flex body styling 
        # that scales them or adds margins.
        await page.evaluate("""() => {
            document.body.style.transform = 'none';
            document.body.style.padding = '0';
            document.body.style.gap = '0';
            
            // Revert all slides to scale(1) and full size without margins
            document.querySelectorAll('.slide').forEach(el => {
                el.style.transform = 'none';
                el.style.marginBottom = '0';
                el.style.margin = '0';
                el.style.position = 'relative';
                el.style.width = '1920px';
                el.style.height = '1080px';
            });
        }""")
        
        # Adding a small delay just in case of any re-layout taking time
        await asyncio.sleep(1)
        
        # Loop over every slide
        slides = await page.locator(".slide").all()
        print(f"Found {len(slides)} slides.")
        
        for i, slide in enumerate(slides):
            print(f"Taking screenshot of slide {i+1}...")
            # Capture screenshot to memory
            img_bytes = await slide.screenshot()
            img_stream = BytesIO(img_bytes)
            
            # Add new slide and embed the image
            s = prs.slides.add_slide(blank_slide_layout)
            s.shapes.add_picture(img_stream, 0, 0, width=prs.slide_width, height=prs.slide_height)
            
        await browser.close()
        
    print(f"Saving presentation to {pptx_path}...")
    prs.save(pptx_path)
    print("Done!")

if __name__ == "__main__":
    asyncio.run(build_presentation())

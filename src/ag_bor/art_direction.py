from typing import Literal
from pydantic import BaseModel, ConfigDict
from .composition import ContentError


class ArtDirection(BaseModel):
    model_config = ConfigDict(extra="forbid")
    typography: Literal["modern", "editorial"]
    palette: Literal["paper", "ink", "accent"]
    alignment: Literal["left", "center"]
    headline_scale: Literal["compact", "bold"]
    image_position: Literal["center", "top", "bottom"]


def luminance(color):
    values = [int(color[i:i+2],16)/255 for i in (1,3,5)]
    linear = [v/12.92 if v <= .04045 else ((v+.055)/1.055)**2.4 for v in values]
    return sum(a*b for a,b in zip(linear,(.2126,.7152,.0722)))


def contrast(a,b):
    x,y = sorted((luminance(a),luminance(b)))
    return (y+.05)/(x+.05)


def style_tokens(direction, brand, title, height):
    paper, ink, accent = brand['background'],brand['foreground'],brand['accent']
    surface = {'paper':paper,'ink':ink,'accent':accent}[direction.palette]
    text = max((paper,ink),key=lambda c: contrast(c,surface))
    if contrast(text,surface) < 4.5:
        raise ContentError("La paleta elegida no ofrece contraste suficiente para el texto")
    large = 110 if direction.headline_scale == 'bold' else 86
    if len(title)>45: large=76
    if len(title)>75: large=62
    if height==1080: large=min(large,90)
    return {'surface':surface,'ink':text,'typeface':'Georgia, serif' if direction.typography=='editorial' else 'Arial, sans-serif','title_size':large,'alignment':direction.alignment,'image_position':direction.image_position,'palette':direction.palette}


def manual_direction(template):
    return ArtDirection(typography='editorial' if template=='product_split' else 'modern',palette='ink' if template=='product_split' else 'paper',alignment='left',headline_scale='bold',image_position='center')

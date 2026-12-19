"""Illustrative model family selection, never guessed hardware specifications."""
import re
def profile(product=''):
 product=product if isinstance(product,str) and re.fullmatch(r'(?:iPhone|iPad|iPod)\d+,\d+',product) else ''
 family='iPad' if product.startswith('iPad') else 'iPod' if product.startswith('iPod') else 'iPhone'
 parts=product[len(family):].split(',') if product else []
 major,minor=map(int,parts) if len(parts)==2 else (0,0)
 modern=(family=='iPhone' and ((major==10 and minor in (3,6)) or major>=11) and product not in ('iPhone12,8','iPhone14,6')) or (family=='iPad' and (major==8 or major>=13))
 return {'family':family,'product':product,'modern':modern}

"""Face-local pixel work for the Sovereign equipment. UV units stay in model pixels."""
from PIL import Image, ImageDraw

DENSITY = 4
# Recess, shadow, local colour, plane, bevel, reflection, hot edge.
SWATCHES = {
    'slate': '090c18 171928 252838 35394e 4a5268 727f90 9babbb',
    'vein':  '070e19 111b2a 1f2d41 323d51 505c71 788598 a4c1c9',
    'steel': '111322 262539 3c3c52 55586e 747d91 a8b4be e2dbca',
    'black': '03050b 090a13 11121e 1c1d2e 2a3042 454555 69687a',
    'wrap':  '120c17 241726 3d2635 563847 76595b b88c71 fbdca4',
    'bone':  '493d3a 786451 a59071 ceba99 e8dcba fff1cf fffbf1',
    'gold':  '69230e a6440e db6a0a ff9d14 ffc33a ffea81 fff8cf',
    'fire':  '791b05 c63a06 f5690c ffa41b ffd648 fff48e fffff0',
    'ice':   '103652 185879 2a92b9 5aceed 96edff d2ffff f7ffff',
    'teal':  '071628 0c2b40 104257 146177 20949b 56d2cf a3fff3',
    'tip':   '073445 04576a 008d9a 05c6c9 25eee9 84fff4 dfffff',
    'core':  '06365c 00668d 0298b5 00d2e7 42ffff b3ffff faffff',
}
SWATCHES = {k: ['#'+colour for colour in ramp.split()] for k,ramp in SWATCHES.items()}


def luminous_part(group, c, mat):
    x, y, _ = [a+b/2 for a,b in zip(c['origin'], c['size'])]
    if group == 'head':
        return (mat == 'fire' and y > -8) or (mat == 'tip' and y > -5)
    if group == 'chest_plate':
        return mat == 'core' or (mat in ('gold','ice') and abs(x) < 1.2 and y < 6)
    return False


def blade_light(group, mat):
    if group == 'Resonance' or mat == 'core':
        return 15
    if group in ('Blade','Barbs','Point') and mat in ('gold','fire','ice'):
        return 15
    return 0


def detail_face(atlas, rect, group, c, mat, face, rng, abyss):
    u,v,w,h = (n*DENSITY for n in rect)
    tile = Image.new('RGBA',(w,h))
    d = ImageDraw.Draw(tile)
    ramp = SWATCHES[mat]
    front = face in ('north','south')
    eye = group == 'head' and luminous_part(group,c,mat)
    gem = mat in ('ice','gold','fire','core','tip')
    contact = 1 if face in ('east','down') else 0
    seed = rng.uniform(.27,.66)
    # Recessed outline, broken bevel and a broad angular reflection.
    for y in range(h):
        b = (y+.5)/h
        for x in range(w):
            a = (x+.5)/w
            edge = min(x,y,w-1-x,h-1-y)
            if gem:
                ridge = seed + (b-.5)*.36
                level = 4 if a < ridge else 2
                if abs(a-ridge) < .12 or a+b*.64 < .45:
                    level += 1
                if abs(b+.34*a-.44) < .075:
                    level += 1
                if mat == 'core' or eye or group == 'Resonance':
                    dist = abs(a-.5)+.8*abs(b-.5)
                    level = 6 if dist < .24 else 5 if dist < .45 else 3 if dist < .68 else 1
                    if eye:
                        level = 6 if abs(a-.5) < .16 and .17 < b < .86 else min(5,level)
                elif group in ('Blade','Barbs','Point'):
                    level = 2 + int(3*abs(2*a-1)) + int(b+.42*a < .53)
                    if .51 < b+.42*a < .62 or .88 < b+.32*a < .96:
                        level += 2
                if edge == 0 and min(w,h)>5:
                    level = 5 if x == 0 or y == 0 else 2
            else:
                slope = b + .46*a
                level = 3 if slope < .9 else 2
                if slope < .42 or abs(slope-.69)<.045:
                    level += 1
                if a > .76:
                    level -= 1
                if edge == 1 and min(w,h)>=7:
                    level = 5 if x==1 or y==1 else 2
                if edge == 0:
                    level = (4 if min(w,h)<6 else 1) if y==0 or x==0 else 0
                level -= contact
            if eye or mat == 'core':
                level += int(level >= 3)
            d.point((x,y),ramp[max(0,min(6,level))])

    if not gem and min(w,h)>=7:
        # Chisel cuts follow the slope. Highlights sit above their contact shadows.
        for _ in range(1+w*h//68):
            x,y = rng.randint(2,w-3),rng.randint(2,h-3)
            reach = min(w-x-2,rng.randint(2,5))
            d.line((x,y,x+reach,y-reach//3),ramp[2])
            d.line((x,y-1,x+reach,y-1-reach//3),ramp[4])
        if mat == 'bone':
            x = rng.randrange(2,w-2)
            d.line([(x,0),(x,h//4),(x-2,h//3),(x-2,h//2)],ramp[1])
            d.line([(x+1,1),(x+1,h//4)],ramp[5])
        if mat in ('slate','steel','vein','black') and w>=11:
            d.line([(1,h//3),(w//3,h//3+2),(w-2,h//3-1)],ramp[1])
            d.line([(2,h//3+1),(w//3,h//3+3),(w-3,h//3)],ramp[4])
            for x in (2,w-4):
                d.rectangle((x,h-5,x+1,h-3),ramp[0])
                d.point((x,h-5),ramp[5])
    if mat == 'vein' and min(w,h)>=6 and (front or face in ('east','west')):
        p = [(w//3,h-2),(w//3,h*2//3),(w*2//3,h//2),(w*2//3,h//3),(w//2,h//4)]
        d.line(p,SWATCHES['teal'][2],width=3)
        d.line(p,SWATCHES['tip'][3])
        d.line([p[2],(w-2,h//2+2)],SWATCHES['teal'][5])
        d.line([p[2],p[3]],SWATCHES['tip'][5])
    if group == 'Resonance' and front:
        d.line((w//2,0,w//2-1,h//2,w//2,h-1),'#f5ffff',width=2)
    if mat == 'wrap' and front:
        d.line((0,h//2,w-1,h//2-3),ramp[4])
    if group == 'Blade' and mat == 'black':
        # Light reflected from the animated-looking crack along the two inner lips.
        for y in range(h):
            colour = SWATCHES['tip'][2 if abs(y/h-.5) > .32 else 4]
            d.line((0,y,w-1,y),SWATCHES['teal'][3])
            d.point((w-1 if face in ('north','east') else 0,y),colour)
    if face == 'north' and group in ('head','chest_plate') and mat in ('slate','black','bone'):
        # Pool coloured reflected light on the metal immediately around the inlay.
        x0,y0,_ = c['origin']
        dx,dy,_ = c['size']
        for j in range(h):
            for i in range(w):
                px,py = x0 + (i+.5)*dx/w, y0 + (j+.5)*dy/h
                if group == 'head':
                    ex,ey = (1.65,-3.55) if abyss else (4.53,-6.69)
                    falloff = abs(abs(px)-ex)/1.65 + abs(py-ey)/1.27
                else:
                    falloff = abs(px)/3.5 + abs(py-4)/4.4
                if falloff >= 1:
                    continue
                tint = (0,204,227) if abyss or (group == 'chest_plate' and px>0) else (255,122,14)
                strength = .58*(1-falloff)
                base = tile.getpixel((i,j))
                d.point((i,j),tuple(min(255,int(base[k]+tint[k]*strength)) for k in range(3)))
    # Restore the older matte finish. Keep the accents confined to the two
    # sockets and the centre of the cuirass, not the engraved helmet or limbs.
    armor = group in ('head','chest_plate','legs_waist') or group.endswith(('_arm','_boots','_greaves'))
    if armor and not luminous_part(group,c,mat):
        metal = mat in ('slate','steel','black','vein','teal')
        crystal = mat in ('gold','fire','ice','tip')
        for j in range(h):
            for i in range(w):
                r,g,b,_ = tile.getpixel((i,j))
                if metal:
                    # Deep blue-black, with muted grooves rather than neon tracery.
                    if g > r*1.55 and b > 85:
                        r,g,b = 25,48,56
                    r,g,b = (int(8+.60*r),int(8+.60*g),int(11+.64*b))
                elif crystal:
                    factor = .60 if group.endswith(('_arm','_greaves','_boots')) else .72
                    r,g,b = (int(t*factor) for t in (r,g,b))
                elif mat == 'bone':
                    r,g,b = (int(12+.77*t) for t in (r,g,b))
                d.point((i,j),(r,g,b))
    atlas.paste(tile,(u,v))

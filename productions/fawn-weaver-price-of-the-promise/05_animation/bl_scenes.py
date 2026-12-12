"""Illustration stills for the BL / PHOTO beats. Every frame is a generic illustration: no real person,
no real logo, no readable signage. Run headless:
  blender -b -P bl_scenes.py -- <scene> [<scene> ...]      (or 'all')
Writes 04_images/generated/<scene>.png at 2112x1188 (10% headroom for the push-in)."""
import bpy, bmesh, math, os, random, sys
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(os.path.dirname(HERE), '04_images', 'generated')
RX, RY = 2112, 1188
SERIF_I = '/usr/share/fonts/truetype/liberation/LiberationSerif-Italic.ttf'
SANS_B = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'

# ---------------------------------------------------------------- helpers
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    try: sc.render.engine = 'CYCLES'
    except TypeError: pass
    sc.cycles.device = 'CPU'; sc.cycles.samples = 48; sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 6; sc.cycles.volume_bounces = 1; sc.cycles.volume_step_rate = 4
    sc.render.resolution_x, sc.render.resolution_y = RX, RY; sc.render.resolution_percentage = 100
    for vt in ('AgX', 'Filmic'):
        try: sc.view_settings.view_transform = vt; break
        except TypeError: continue
    try: sc.view_settings.look = 'AgX - Medium High Contrast'
    except TypeError: pass
    w = bpy.data.worlds.new('W'); sc.world = w; w.use_nodes = True
    bg = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND'); bg.inputs[0].default_value = (0, 0, 0, 1); bg.inputs[1].default_value = 0
    sc.view_settings.exposure = 0.0
    random.seed(7)
    return sc

def world(col, strength):
    bg = next(n for n in bpy.context.scene.world.node_tree.nodes if n.type == 'BACKGROUND')
    bg.inputs[0].default_value = (*col, 1); bg.inputs[1].default_value = strength

def mat(name, col=(.5, .5, .5), rough=.5, metal=0., emit=None, estr=0., alpha=1., trans=0., ior=1.45):
    m = bpy.data.materials.new(name); m.use_nodes = True
    p = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    p.inputs['Base Color'].default_value = (*col, 1); p.inputs['Roughness'].default_value = rough
    p.inputs['Metallic'].default_value = metal; p.inputs['IOR'].default_value = ior
    if trans: p.inputs['Transmission Weight'].default_value = trans
    if emit: p.inputs['Emission Color'].default_value = (*emit, 1); p.inputs['Emission Strength'].default_value = estr
    if alpha < 1: p.inputs['Alpha'].default_value = alpha
    return m

def noise_mat(name, c1, c2, scale=8, rough=.7, bump=.2, stretch=(1, 1, 1)):
    """wood / cardboard / stone: two-tone noise color + bump"""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree
    p = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'); p.inputs['Roughness'].default_value = rough
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = stretch
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = scale; nz.inputs['Detail'].default_value = 8
    cr = nt.nodes.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].color = (*c1, 1); cr.color_ramp.elements[1].color = (*c2, 1)
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = bump
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector']); nt.links.new(mp.outputs['Vector'], nz.inputs['Vector'])
    nt.links.new(nz.outputs['Fac'], cr.inputs['Fac']); nt.links.new(cr.outputs['Color'], p.inputs['Base Color'])
    nt.links.new(nz.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], p.inputs['Normal'])
    return m

def emis(name, col, s):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree
    for n in list(nt.nodes):
        if n.type == 'BSDF_PRINCIPLED': nt.nodes.remove(n)
    e = nt.nodes.new('ShaderNodeEmission'); e.inputs[0].default_value = (*col, 1); e.inputs[1].default_value = s
    out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'); nt.links.new(e.outputs[0], out.inputs[0])
    return m

def grad_sky(name, bottom, top, s=1.0):
    """emission plane with vertical gradient (for windows / backdrops)"""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree
    for n in list(nt.nodes):
        if n.type == 'BSDF_PRINCIPLED': nt.nodes.remove(n)
    tc = nt.nodes.new('ShaderNodeTexCoord'); sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    cr = nt.nodes.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].color = (*bottom, 1); cr.color_ramp.elements[1].color = (*top, 1)
    e = nt.nodes.new('ShaderNodeEmission'); e.inputs[1].default_value = s
    out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL')
    nt.links.new(tc.outputs['UV'], sep.inputs[0]); nt.links.new(sep.outputs['Y'], cr.inputs['Fac'])
    nt.links.new(cr.outputs['Color'], e.inputs[0]); nt.links.new(e.outputs[0], out.inputs[0])
    return m

def vol_box(loc, size, density=.02, col=(1, 1, 1), anis=.3):
    bpy.ops.mesh.primitive_cube_add(location=loc); o = bpy.context.object; o.scale = [s / 2 for s in size]
    m = bpy.data.materials.new('vol'); m.use_nodes = True; nt = m.node_tree
    for n in list(nt.nodes):
        if n.type == 'BSDF_PRINCIPLED': nt.nodes.remove(n)
    v = nt.nodes.new('ShaderNodeVolumePrincipled'); v.inputs['Density'].default_value = density
    v.inputs['Color'].default_value = (*col, 1); v.inputs['Anisotropy'].default_value = anis
    out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'); nt.links.new(v.outputs[0], out.inputs['Volume'])
    o.data.materials.append(m); o.visible_shadow = False
    return o

def cube(loc, size, m=None, rot=(0, 0, 0), bevel=0):
    bpy.ops.mesh.primitive_cube_add(location=loc, rotation=rot); o = bpy.context.object; o.scale = [s / 2 for s in size]
    bpy.ops.object.transform_apply(scale=True)
    if bevel:
        b = o.modifiers.new('b', 'BEVEL'); b.width = bevel; b.segments = 2
    if m: o.data.materials.append(m)
    return o

def plane(loc, size, m=None, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_plane_add(location=loc, rotation=rot); o = bpy.context.object; o.scale = (size[0] / 2, size[1] / 2, 1)
    bpy.ops.object.transform_apply(scale=True)
    if m: o.data.materials.append(m)
    return o

def cyl(loc, r, depth, m=None, rot=(0, 0, 0), verts=32):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=depth, location=loc, rotation=rot); o = bpy.context.object
    bpy.ops.object.shade_smooth()
    if m: o.data.materials.append(m)
    return o

def text(s, loc, size, m, font=SANS_B, rot=(0, 0, 0), align='CENTER', extrude=0.0):
    bpy.ops.object.text_add(location=loc, rotation=rot); o = bpy.context.object
    o.data.body = s; o.data.size = size; o.data.align_x = align; o.data.align_y = 'CENTER'; o.data.extrude = extrude
    try: o.data.font = bpy.data.fonts.load(font)
    except Exception: pass
    o.data.materials.append(m)
    return o

def area(loc, rot, energy, size=2, col=(1, 1, 1), shape='RECTANGLE', sy=None):
    bpy.ops.object.light_add(type='AREA', location=loc, rotation=rot); l = bpy.context.object
    l.data.energy = energy; l.data.color = col; l.data.shape = shape; l.data.size = size
    if sy: l.data.size_y = sy
    return l

def spot(loc, rot, energy, angle=30, col=(1, 1, 1), blend=.3, radius=.05):
    bpy.ops.object.light_add(type='SPOT', location=loc, rotation=rot); l = bpy.context.object
    l.data.energy = energy; l.data.color = col; l.data.spot_size = math.radians(angle); l.data.spot_blend = blend
    l.data.shadow_soft_size = radius
    return l

def sun(rot, energy, col=(1, 1, 1), ang=2):
    bpy.ops.object.light_add(type='SUN', rotation=rot); l = bpy.context.object
    l.data.energy = energy; l.data.color = col; l.data.angle = math.radians(ang)
    return l

def point(loc, energy, col=(1, 1, 1), r=.1):
    bpy.ops.object.light_add(type='POINT', location=loc); l = bpy.context.object
    l.data.energy = energy; l.data.color = col; l.data.shadow_soft_size = r
    return l

def camera(loc, target, lens=35, dof=None, fstop=2.8):
    bpy.ops.object.camera_add(location=loc); c = bpy.context.object
    d = Vector(target) - Vector(loc); c.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    c.data.lens = lens; bpy.context.scene.camera = c
    if dof:
        c.data.dof.use_dof = True; c.data.dof.focus_distance = dof; c.data.dof.aperture_fstop = fstop
    return c

def lathe(profile, m, loc=(0, 0, 0), steps=48):
    """profile: list of (r, z) -> surface of revolution"""
    bm = bmesh.new(); rings = []
    for i in range(steps):
        a = 2 * math.pi * i / steps
        rings.append([bm.verts.new((r * math.cos(a), r * math.sin(a), z)) for r, z in profile])
    for i in range(steps):
        A, B = rings[i], rings[(i + 1) % steps]
        for j in range(len(profile) - 1):
            bm.faces.new((A[j], B[j], B[j + 1], A[j + 1]))
    me = bpy.data.meshes.new('lathe'); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new('lathe', me); bpy.context.collection.objects.link(o); o.location = loc
    for p in me.polygons: p.use_smooth = True
    o.data.materials.append(m)
    return o

def barrel(loc, m_wood, m_hoop, rot=(0, math.pi / 2, 0), L=.9, R=.3):
    prof = [(R * (.86 + .14 * math.sin(math.pi * i / 10)), -L / 2 + L * i / 10) for i in range(11)]
    o = lathe([(0.001, -L / 2)] + prof + [(0.001, L / 2)], m_wood, steps=28); o.location = loc; o.rotation_euler = rot
    for z in (-.36, -.18, .18, .36):
        r = R * (.86 + .14 * math.sin(math.pi * (z / L + .5))) + .006
        bpy.ops.mesh.primitive_torus_add(major_radius=r, minor_radius=.012, major_segments=28, minor_segments=6)
        h = bpy.context.object; h.data.materials.append(m_hoop); h.parent = o; h.location = (0, 0, z * L / .9)
    return o

def bottle_profile(h=1.0):
    return [(0.001, 0), (.15, 0), (.16, .02), (.16, .55), (.15, .62), (.11, .68), (.055, .74), (.05, .92), (.058, .93), (.058, .97), (.001, .97)]

def save(name):
    os.makedirs(OUT, exist_ok=True); sc = bpy.context.scene
    sc.render.filepath = os.path.join(OUT, name + '.png'); sc.render.image_settings.file_format = 'PNG'
    bpy.ops.render.render(write_still=True); print('WROTE', sc.render.filepath, flush=True)

WARM = (1., .62, .3); AMBER = (1., .5, .15); COOL = (.35, .5, .8)

# ---------------------------------------------------------------- scenes
def airport():
    reset(); world((.02, .025, .04), 1)
    floor = mat('floor', (.05, .05, .055), .12); plane((0, 20, 0), (14, 60), floor)
    plane((0, 20, 5.5), (14, 60), mat('ceil', (.15, .15, .16), .8), rot=(math.pi, 0, 0))
    for i in range(16):
        cube((0, i * 3.6, 5.45), (4.5, .35, .05), emis('strip', (1, .93, .82), 18))
    sky = grad_sky('dusk', (1., .42, .16), (.05, .09, .25), 3.0); plane((6.95, 20, 2.75), (60, 5.5), sky, rot=(math.pi / 2, 0, math.pi / 2))
    for i in range(18):
        cube((6.8, -1 + i * 3.4, 2.75), (.25, .25, 5.5), mat('mull', (.03, .03, .03), .4))
        cyl((-3.5, i * 4.2, 2.75), .3, 5.5, mat('col', (.6, .6, .62), .3, .3))
    for i in range(7):  # gate seating
        for k in range(5): cube((-5.6, 3 + i * 6 + k * .7, .4), (1.2, .6, .1), mat('seat', (.08, .08, .1), .5))
    camera((-1.2, -5, 1.55), (1.2, 30, 1.6), 28)

def board(dark=False):
    reset(); world((0.005, 0.005, 0.008), 1)
    cube((0, 0, 0), (8, .3, 4.6), mat('frame', (.02, .02, .022), .35, .6), bevel=.03)
    on = emis('on', (1., .55, .15), 2.2); off = mat('off', (.03, .03, .03), .4)
    for r in range(10):
        lit = not (dark and r == 6)
        y = 1.85 - r * .41
        for c, (x, w) in enumerate([(-3.35, .9), (-2.05, 1.3), (-0.05, 2.4), (2.1, .9), (3.15, .8)]):
            # blocks of 'characters' as small bars: unreadable, but read as a departures board
            n = int(w / .13)
            for k in range(n):
                if random.random() < .18: continue
                cube((x - w / 2 + k * .13 + .06, -.17, y), (.075, .02, .2), on if lit else off)
    plane((0, -6, -2.3), (30, 20), mat('fl', (.03, .03, .035), .08))
    camera((-3.0, -10.5, -.9), (.2, 0, .1), 40, dof=11, fstop=2.0)

def courthouse(day=False):
    reset()
    stone = noise_mat('stone', (.55, .52, .47), (.68, .65, .6), 3, .7, .05)
    if day: world((.55, .6, .68), 1.2); sun((math.radians(55), 0, math.radians(30)), 3, (1, .96, .9))
    else: world((.01, .015, .03), 1)
    for i in range(5): cube((0, -6 - i * .45, .15 + i * .3 - 1.2), (16 + i * .8, .9 + i * .45, .3), stone)
    cube((0, -2, 3.4), (15, 6, 8.9), stone)
    cube((0, -5.2, 7.3), (14.6, 1.2, 1.2), stone)
    bm = bmesh.new(); tri = [(-7.5, 0), (7.5, 0), (0, 2.1)]
    f = [bm.verts.new((x, -5.8, 7.9 + z)) for x, z in tri]; b = [bm.verts.new((x, 1.0, 7.9 + z)) for x, z in tri]
    bm.faces.new(f); bm.faces.new(b[::-1])
    for i in range(3): bm.faces.new((f[i], f[(i + 1) % 3], b[(i + 1) % 3], b[i]))
    me = bpy.data.meshes.new('ped'); bm.to_mesh(me); bm.free(); ped = bpy.data.objects.new('ped', me)
    bpy.context.collection.objects.link(ped); ped.data.materials.append(stone)
    for i in range(8):
        x = -6.3 + i * 1.8; cyl((x, -5.4, 3.2), .38, 7.0, stone, verts=24)
        cube((x, -5.4, -.15), (1, 1, .3), stone); cube((x, -5.4, 6.75), (1, 1, .3), stone)
    win = emis('win', (1, .75, .45), 0 if day else 3) if not day else mat('glass', (.05, .06, .08), .1)
    for i in range(6): cube((-5.4 + i * 2.16, -4.98, 3), (1.0, .05, 3.6), win)
    if not day:
        for i in range(8): spot((-6.3 + i * 1.8, -7.6, -.2), (math.radians(-12), 0, 0), 400, 25, (1, .78, .5), .5)
        area((0, -30, 25), (math.radians(60), 0, 0), 600, 20, COOL)
    plane((0, -15, -1.4), (80, 30), mat('plaza', (.12, .12, .13), .35))
    camera((-9, -26, 1.2), (0, -4, 4.5), 30)

def hills():
    """layered ridgelines at dawn with mist between them (atmospheric perspective done by hand)"""
    reset(); world((.02, .02, .03), 1)
    plane((0, 200, 38), (600, 110), grad_sky('dawn', (1., .5, .2), (.16, .16, .3), 2.2), rot=(math.pi / 2, 0, 0))
    bpy.ops.mesh.primitive_uv_sphere_add(radius=2.6, location=(16, 195, 5.6)); bpy.context.object.data.materials.append(emis('sun', (1, .85, .6), 30))
    far, near = (1., .5, .26), (.025, .03, .025)
    for i in range(7):
        y = 160 - i * 24; k = i / 6.0; col = tuple(lerp_ for lerp_ in (far[j] + (near[j] - far[j]) * k for j in range(3)))
        bm = bmesh.new(); top, bot = [], []; ph = random.uniform(0, 9)
        for xi in range(241):
            x = -150 + xi * 1.25
            h = 2.2 + 1.8 * math.sin(x * .03 + ph) + 1.0 * math.sin(x * .071 + ph * 2) + .4 * math.sin(x * .19 + ph)
            h += .5 * random.random() * (1 + k)            # tree-line texture on the ridge
            h -= i * .9
            top.append(bm.verts.new((x, y, h))); bot.append(bm.verts.new((x, y, -20)))
        for xi in range(240): bm.faces.new((bot[xi], bot[xi + 1], top[xi + 1], top[xi]))
        me = bpy.data.meshes.new('ridge'); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new('ridge', me)
        bpy.context.collection.objects.link(o); o.data.materials.append(emis('r%d' % i, col, 1.0))
        if i < 6: vol_box((0, y - 12, -3 - i * .9), (320, 14, 5), .03 + .03 * k, (1, .8, .65), 0)
        point((14, 150, 12), 0, (1, 1, 1))
    camera((0, -10, -1.2), (0, 100, .6), 50)

def archive():
    reset(); world((.01, .01, .012), 1)
    card = noise_mat('card', (.42, .3, .18), (.55, .4, .24), 30, .85, .1)
    for col in range(6):
        for row in range(4):
            if random.random() < .12: continue
            cube((-3 + col * 1.25 + random.uniform(-.05, .05), 2.5 + random.uniform(0, .2), .45 + row * .82), (1.15, 1.4, .78), card, bevel=.01)
    shelf = mat('shelf', (.15, .15, .16), .4, .8)
    for row in range(5): cube((.1, 2.6, .04 + row * .82), (8, 1.6, .05), shelf)
    led = mat('ledger', (.12, .04, .03), .6)
    for i in range(4): cube((.6 + i * .02, .2, .05 + i * .1), (1.6, 1.1, .09), led, rot=(0, 0, random.uniform(-.1, .1)), bevel=.01)
    folder = mat('folder', (.75, .62, .38), .8); f = cube((-1.0, -.2, .03), (1.7, 1.15, .02), folder, rot=(0, 0, .12))
    text('GREEN', (-1.05, -.2, .05), .3, mat('ink', (.04, .04, .06), .6), SERIF_I, rot=(0, 0, .12))
    plane((0, 0, 0), (20, 20), noise_mat('table', (.12, .07, .04), (.2, .12, .07), 4, .5, .05, (1, 8, 1)))
    spot((-1.5, -1.5, 4), (math.radians(20), math.radians(-15), 0), 900, 35, (1, .82, .6), .6, .3)
    area((4, 3, 3), (0, math.radians(60), math.radians(30)), 50, 3, COOL)
    camera((-1.6, -3.4, 2.1), (-.6, .3, .2), 45, dof=3.8, fstop=2.2)

def bottle():
    reset()
    glass = mat('glass', (1, 1, 1), .02, trans=1, ior=1.5); liquid = mat('liq', (.85, .38, .08), .05, trans=1, ior=1.34)
    lathe(bottle_profile(), glass); lathe([(0.001, .03), (.145, .03), (.145, .58), (.001, .58)], liquid)
    cyl((0, 0, .985), .062, .05, mat('cork', (.05, .04, .03), .6))
    plane((0, 0, 0), (40, 40), mat('blk', (.005, .005, .005), .55))
    area((-1, 1, .7), (math.radians(90), 0, math.radians(-135)), 60, .2, WARM, sy=2)
    area((1, 1, .7), (math.radians(90), 0, math.radians(135)), 60, .2, WARM, sy=2)
    area((0, 1.4, .5), (math.radians(-90), 0, 0), 25, 1.2, AMBER)
    camera((0, -3.6, .5), (0, 0, .5), 62)

def ledger(name=False):
    reset(); world((.008, .007, .006), 1)
    paper = noise_mat('paper', (.72, .64, .48), (.82, .75, .6), 6, .9, .02)
    for s in (-1, 1):
        p = cube((s * .52, 0, .04), (1.0, 1.4, .06), paper); p.rotation_euler.y = -s * .05
    rule = mat('rule', (.35, .28, .22), .8)
    for s in (-1, 1):
        for i in range(18): cube((s * .52, -.6 + i * .07, .073 + abs(s * .02)), (.88, .003, .001), rule)
        cube((s * .52 - .25, 0, .074), (.003, 1.26, .001), mat('red', (.5, .12, .08), .8))
    ink = mat('ink', (.03, .025, .04), .5)
    for i, w in enumerate([.5, .3, .62, .4, .55, .28, .45]):  # faded old entries, as strokes
        if i == 3: continue
        cube((-.6 + w / 2 - .1, .45 - i * .14, .075), (w, .006, .001), mat('old', (.3, .22, .16), .8))
    if name: tn = text('Nearest Green', (-.5, .03, .1), .085, ink, SERIF_I, align='CENTER'); tn.visible_shadow = False
    cube((0, 0, .02), (2.2, 1.6, .04), mat('cover', (.12, .05, .03), .6))
    plane((0, 0, 0), (12, 12), noise_mat('desk', (.06, .035, .02), (.12, .07, .04), 4, .45, .04, (1, 8, 1)))
    spot((-1.2, -1, 2.4), (math.radians(28), math.radians(-25), 0), 380, 40, (1, .8, .55), .7, .2)
    camera((-.6, -1.2, 1.0), (-.48, .05, .08), 50, dof=1.5, fstop=2.8)

def stage(lights=4, crowd=True):
    reset(); bpy.context.scene.view_settings.exposure = .8; world((.003, .003, .005), 1)
    cube((0, 4, .5), (14, 6, 1), mat('stg', (.02, .02, .025), .3))
    pod = lathe([(0.001, 0), (.35, 0), (.32, .1), (.25, 1.05), (.36, 1.15), (.38, 1.2), (.001, 1.2)], mat('pod', (.25, .22, .2), .3, .6))
    pod.location = (0, 3, 1); pod.scale = (1.2, .8, 1)
    cube((0, 9, 4), (16, .2, 8), mat('bk', (.015, .015, .02), .6))
    for i in range(4):
        if i >= lights: continue
        x = [-4.5, -1.5, 1.5, 4.5][i]
        spot((x, 1, 9), (math.radians(-18), math.radians(x * -3), 0), 12000, 16, (1, .86, .65), .25)
    if lights: spot((0, -2, 8), (math.radians(28), 0, 0), 6000, 10, (1, .9, .75), .2)
    vol_box((0, 4, 5), (16, 12, 10), .025, (1, 1, 1), .4)
    if crowd:  # out-of-focus crowd lights in the foreground
        for i in range(60):
            bpy.ops.mesh.primitive_uv_sphere_add(radius=.05, location=(random.uniform(-7, 7), random.uniform(-7.5, -5.5), random.uniform(.6, 2.6)))
            bpy.context.object.data.materials.append(emis('bk', random.choice([(1, .6, .25), (1, .8, .55), (.5, .6, 1)]), 6))
        for i in range(30):
            bpy.ops.mesh.primitive_uv_sphere_add(radius=.35, location=(random.uniform(-6, 6), random.uniform(-4.5, -3), random.uniform(.3, .9)))
            bpy.context.object.scale.z = 1.4; bpy.context.object.data.materials.append(mat('head', (.004, .004, .004), .7))
    camera((0, -9, 1.7), (0, 3, 2.1), 40, dof=12, fstop=.9)

def rickhouse(golden=False):
    reset(); bpy.context.scene.view_settings.exposure = .8; world((.01, .008, .006), 1)
    wood = noise_mat('oak', (.22, .1, .04), (.36, .18, .07), 3, .7, .15, (1, 1, 6)); hoop = mat('hoop', (.06, .06, .06), .5, .8)
    rack = noise_mat('rack', (.15, .1, .06), (.25, .17, .1), 3, .8, .1)
    for side in (-1, 1):
        for tier in range(5):
            z = .35 + tier * .75
            cube((side * 2.0, 15, z - .33), (.12, 40, .08), rack); cube((side * 2.0 + side * .9, 15, z - .33), (.12, 40, .08), rack)
            for k in range(38):
                barrel((side * 2.45, k * 1.0 - 2, z), wood, hoop, rot=(0, math.pi / 2, 0))
        for k in range(10): cube((side * 3.0, k * 4 - 2, 2), (.15, .15, 4.2), rack)
    plane((0, 15, 0), (12, 44), noise_mat('dirt', (.08, .06, .04), (.14, .1, .07), 5, .95, .2))
    plane((0, 15, 4.2), (12, 44), rack, rot=(math.pi, 0, 0))
    for side in (-1, 1): cube((side * 4, 15, 2.1), (.1, 44, 4.2), noise_mat('wall', (.2, .17, .14), (.3, .26, .2), 2, .9, .1))
    if golden:
        plane((0, 37, 2), (3.2, 4), emis('door', (1, .62, .28), 25), rot=(math.pi / 2, 0, 0))
        area((0, 36.5, 2.2), (math.radians(-90), 0, 0), 4000, 3, (1, .6, .3))
        vol_box((0, 15, 2.1), (8, 44, 4.2), .05, (1, .9, .8), .7)
    else:
        for k in range(4): spot((3.9, k * 9 + 2, 3.9), (0, math.radians(-70), math.radians(-10)), 6000, 9, (1, .8, .55), .1)
        vol_box((0, 15, 2.1), (8, 44, 4.2), .035, (1, .95, .9), .6)
        point((0, 4, 3.6), 250, (1, .7, .4), .3); point((0, 14, 3.6), 250, (1, .7, .4), .3)
    camera((0, -3.5, 1.5), (0, 20, 1.7), 26)

def tags():
    reset(); world((.01, .009, .008), 1)
    wood = noise_mat('oak', (.22, .1, .04), (.36, .18, .07), 3, .7, .15, (1, 1, 6)); hoop = mat('hoop', (.06, .06, .06), .5, .8)
    tag = mat('tag', (.82, .78, .66), .9); ink = mat('ink', (.05, .05, .06), .6); string = mat('str', (.6, .55, .45), .9)
    for k in range(9):
        b = barrel((k * .66 - 2.6, 0, .3), wood, hoop, rot=(math.pi / 2, 0, 0))
        tg = cube((k * .66 - 2.6 + .08, -.47, .18), (.16, .004, .26), tag, rot=(0, random.uniform(-.2, .2), 0))
        cube((k * .66 - 2.6 + .06, -.465, .37), (.003, .003, .16), string)
        for j in range(3): cube((k * .66 - 2.6 + .08, -.475, .27 - j * .045), (.11 - j * .03, .001, .012), ink, rot=(0, tg.rotation_euler.y, 0))
    plane((0, 0, -.01), (14, 10), noise_mat('dirt', (.08, .06, .04), (.14, .1, .07), 5, .95, .2))
    spot((-3, -3, 2.4), (math.radians(55), 0, math.radians(-45)), 900, 30, (1, .8, .55), .6, .2)
    area((2, -2, 1.5), (math.radians(70), 0, math.radians(40)), 20, 2, COOL)
    camera((-2.2, -2.1, .55), (-.3, 0, .28), 40, dof=2.6, fstop=1.8)

def conference():
    reset(); world((.005, .006, .01), 1)
    wood = noise_mat('tbl', (.06, .03, .015), (.12, .06, .03), 3, .25, .02, (1, 10, 1))
    cube((0, 3, .76), (2.2, 7, .07), wood, bevel=.02)
    for side in (-1, 1):
        for k in range(6):
            y = .5 + k * 1.05; x = side * 1.55
            cube((x, y, .5), (.55, .55, .09), mat('ch', (.03, .03, .035), .5)); cube((x + side * .27, y, .85), (.07, .5, .7), mat('ch', (.03, .03, .035), .5))
            cyl((x, y, .25), .03, .5, mat('chrome', (.6, .6, .6), .2, 1))
    plane((0, 7.2, 1.7), (9, 3.4), grad_sky('night', (.02, .03, .07), (.005, .008, .02), 1), rot=(math.pi / 2, 0, 0))
    for i in range(140):  # city lights through the glass
        cube((random.uniform(-4.5, 4.5), 7.15, random.uniform(.2, 1.6)), (.03, .01, .03), emis('cl', random.choice([(1, .8, .5), (1, .95, .9), (.7, .8, 1)]), random.uniform(5, 30)))
    plane((0, 3, 0), (10, 10), mat('carp', (.03, .03, .035), .9))
    area((0, 6.5, 2.4), (math.radians(-80), 0, 0), 40, 6, COOL)
    point((0, 3, 2.6), 12, (1, .8, .55), .5)
    camera((0, -2.2, 1.45), (0, 4, .9), 30)

def clock():
    reset(); world((.006, .005, .005), 1)
    plane((0, 1.2, 1.2), (6, 3), mat('wall', (.1, .09, .08), .9), rot=(math.pi / 2, 0, 0))
    face = cyl((0, 1.18, 1.38), .38, .04, mat('face', (.85, .82, .74), .5), rot=(math.pi / 2, 0, 0), verts=64)
    cyl((0, 1.2, 1.38), .41, .05, mat('rim', (.08, .08, .08), .3, .9), rot=(math.pi / 2, 0, 0), verts=64)
    blk = mat('hand', (.02, .02, .02), .4)
    for i in range(12):
        a = i * math.pi / 6; cube((math.sin(a) * .32, 1.155, 1.38 + math.cos(a) * .32), (.015, .005, .05), blk, rot=(0, -a, 0))
    cube((0, 1.15, 1.38 + .1), (.024, .005, .2), blk); cube((-.007, 1.148, 1.38 + .14), (.014, .005, .3), blk, rot=(0, .05, 0))
    desk = noise_mat('desk', (.06, .035, .02), (.12, .07, .04), 4, .35, .03, (1, 8, 1)); cube((0, 0, .72), (3, 1.6, .05), desk)
    env = mat('env', (.82, .78, .7), .85); e = cube((.15, -.1, .752), (.42, .28, .008), env, rot=(0, 0, -.18))
    cube((.15, -.1, .757), (.3, .006, .001), mat('flap', (.6, .56, .5), .9), rot=(0, 0, -.18))
    spot((.8, -1.2, 2.2), (math.radians(35), math.radians(25), 0), 300, 35, (1, .78, .5), .7, .2)
    area((-1.5, .5, 2), (0, math.radians(-50), 0), 15, 1, COOL)
    camera((-.4, -1.9, 1.02), (.06, .3, 1.02), 35, dof=1.9, fstop=2.4)

def bottles():
    reset()
    glass = mat('glass', (1, 1, 1), .02, trans=1, ior=1.5); liquid = mat('liq', (.85, .38, .08), .05, trans=1, ior=1.34)
    for k in range(9):
        x = k * .36 - 1.44
        b = lathe(bottle_profile(), glass); b.location.x = x
        l = lathe([(0.001, .03), (.145, .03), (.145, .58), (.001, .58)], liquid); l.location.x = x
    plane((0, 0, 0), (10, 6), mat('shelf', (.02, .015, .01), .15))
    plane((0, 1.2, 1), (8, 3), grad_sky('glow', (1, .45, .1), (.15, .04, .0), 2.5), rot=(math.pi / 2, 0, 0))
    area((0, -2, 2), (math.radians(45), 0, 0), 15, 2, WARM)
    camera((-2.7, -2.7, .62), (0, .1, .45), 45, dof=3.6, fstop=2.2)

def door():
    reset(); world((.003, .003, .004), 1)
    wall = mat('wall', (.32, .3, .27), .85); plane((0, 1, 1.5), (8, 3), wall, rot=(math.pi / 2, 0, 0))
    wood = noise_mat('door', (.12, .07, .04), (.2, .12, .07), 3, .4, .03, (1, 1, 6)); cube((0, .98, 1.05), (.95, .06, 2.1), wood, bevel=.01)
    cube((0, .945, 1.45), (.6, .02, .7), mat('frost', (.8, .82, .85), .45, trans=.6))
    cube((0, .948, 1.0), (.36, .004, .09), mat('ghost', (.24, .14, .08), .5))  # paler rectangle where a nameplate was
    for x in (-.16, .16): cyl((x, .944, 1.0), .006, .01, mat('hole', (0, 0, 0), .9), rot=(math.pi / 2, 0, 0), verts=12)
    cyl((.36, .93, 1.0), .03, .1, mat('brass', (.6, .45, .2), .25, 1), rot=(math.pi / 2, 0, 0))
    plane((0, 0, 0), (8, 8), mat('fl', (.06, .06, .065), .3))
    area((-2.5, -1, 2.4), (math.radians(60), 0, math.radians(-60)), 60, 1.5, COOL)   # light from the hall window
    point((1.5, -1.5, 2.5), 6, (1, .8, .6), .3)
    camera((-.9, -2.2, 1.25), (0, .9, 1.1), 38)

def scales():
    reset()
    plane((0, 3, 2), (12, 6), grad_sky('back', (.9, .55, .22), (.05, .02, .01), 1.6), rot=(math.pi / 2, 0, 0))
    blk = mat('sil', (.004, .004, .004), .4, .5)
    cyl((0, 0, .03), .5, .06, blk, verts=48); cyl((0, 0, 1.0), .03, 1.9, blk)
    cube((0, 0, 1.95), (2.2, .05, .05), blk); bpy.ops.mesh.primitive_uv_sphere_add(radius=.07, location=(0, 0, 2.02)); bpy.context.object.data.materials.append(blk)
    for s in (-1, 1):
        x = s * 1.05
        for a in (0, 2.1, 4.2): cube((x + .2 * math.cos(a) * .5, .2 * math.sin(a) * .5, 1.55), (.004, .004, .8), blk, rot=(math.sin(a) * .2, math.cos(a) * .2 * -s, 0))
        lathe([(0.001, 0), (.3, .02), (.34, .09), (.001, .09)], blk, loc=(x, 0, 1.12))
    plane((0, 0, 0), (12, 8), mat('fl', (.01, .008, .006), .3))
    camera((0, -5.2, 1.3), (0, 0, 1.25), 50)

def town():
    """generic small-town square at first light: brick storefronts, a central brick building with a cupola"""
    reset(); world((.5, .4, .38), .5)
    brick = noise_mat('brick', (.32, .12, .07), (.45, .2, .12), 18, .85, .2); trim = mat('trim', (.75, .72, .66), .7)
    winm = emis('w', (1, .72, .4), 2.5)
    cube((0, 0, 2.5), (8, 8, 5), brick); cube((0, 0, 5.15), (8.4, 8.4, .3), trim)
    cube((0, 0, 6.1), (2, 2, 1.6), trim); bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=1.6, depth=1.6, location=(0, 0, 7.7), rotation=(0, 0, math.pi / 4))
    bpy.context.object.data.materials.append(mat('roof', (.15, .2, .18), .5, .6))
    for i in range(4):
        for f in (-1, 1): cube((-2.7 + i * 1.8, -4.01, 2.2 + f * 1.1), (.8, .05, 1.3), winm if random.random() < .5 else mat('dw', (.05, .05, .06), .1))
    for side, (x0, y0, dx, dy, rot) in enumerate([(-22, 14, 1, 0, 0), (-22, -16, 1, 0, 0)]):
        for k in range(10):
            h = random.uniform(5, 8); w = random.uniform(3.6, 4.6)
            cube((x0 + k * 4.6, y0, h / 2), (w, 5, h), noise_mat('b%d' % k, random.choice([(.3, .11, .06), (.35, .25, .18), (.4, .16, .1)]), (.48, .25, .14), 18, .85, .2))
            for j in range(3): cube((x0 + k * 4.6 - 1 + j, y0 - 2.52 * (1 if y0 > 0 else -1), h - 1.6), (.6, .05, 1.1), winm if random.random() < .35 else mat('dw', (.05, .05, .06), .1))
    plane((0, 0, 0), (120, 120), mat('road', (.08, .08, .085), .4))
    sun((math.radians(84), 0, math.radians(-130)), 3, (1, .6, .35), 2)
    vol_box((0, 0, 6), (90, 90, 12), .012, (1, .85, .75), .4)
    camera((-15, -9.5, 1.8), (0, 0, 4.2), 30)

SCENES = {
    'airport': airport, 'board_on': lambda: board(False), 'board_off': lambda: board(True),
    'courthouse_night': lambda: courthouse(False), 'courthouse_day': lambda: courthouse(True),
    'hills': hills, 'town': town, 'archive': archive, 'bottle': bottle,
    'ledger_blank': lambda: ledger(False), 'ledger_name': lambda: ledger(True),
    'stage_crowd': lambda: stage(4, True), 'stage_4': lambda: stage(4, False), 'stage_2': lambda: stage(2, False), 'stage_0': lambda: stage(0, False),
    'rickhouse': lambda: rickhouse(False), 'rickhouse_gold': lambda: rickhouse(True), 'tags': tags,
    'conference': conference, 'clock': clock, 'bottles': bottles, 'door': door, 'scales': scales,
}

if __name__ == '__main__':
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    if args and args[0] == 'preview':
        RX, RY = 704, 396; args = args[1:]
    names = list(SCENES) if (not args or args == ['all']) else args
    for n in names:
        SCENES[n]()
        if RX < 1000: bpy.context.scene.cycles.samples = 16
        save(n if RX > 1000 else 'preview_' + n)

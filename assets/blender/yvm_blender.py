import math
import random

import bpy
from mathutils import Vector

FPS = 30
_mats: dict[str, bpy.types.Material] = {}


def reset(frames: int, fps: int = 30, width: int = 1920, height: int = 1080, samples: int = 32, sky: str = "#9db7d5"):
    global FPS
    FPS = fps
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.frame_start, scene.frame_end = 1, frames
    scene.render.fps = fps
    scene.render.resolution_x, scene.render.resolution_y = width, height
    for engine in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT"):
        try:
            scene.render.engine = engine
            break
        except TypeError:
            continue
    try:
        scene.eevee.taa_render_samples = samples
    except AttributeError:
        pass
    scene.render.image_settings.file_format = "PNG"
    scene.render.film_transparent = False
    try:
        scene.view_settings.view_transform = "AgX"
    except TypeError:
        scene.view_settings.view_transform = "Filmic"
    world = bpy.data.worlds.new("World")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (*_rgb(sky), 1)
    bg.inputs["Strength"].default_value = 0.8
    return scene


def _rgb(hex_color: str) -> tuple[float, float, float]:
    h = hex_color.lstrip("#")
    srgb = [int(h[i : i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in srgb)


def material(color: str, roughness: float = 0.6, metallic: float = 0.0, emission: float = 0.0, alpha: float = 1.0):
    key = f"{color}-{roughness}-{metallic}-{emission}-{alpha}"
    if key in _mats:
        return _mats[key]
    mat = bpy.data.materials.new(key)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*_rgb(color), 1)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if emission:
        bsdf.inputs["Emission Color"].default_value = (*_rgb(color), 1)
        bsdf.inputs["Emission Strength"].default_value = emission
    if alpha < 1:
        bsdf.inputs["Alpha"].default_value = alpha
        try:
            mat.surface_render_method = "BLENDED"
        except AttributeError:
            mat.blend_method = "BLEND"
    _mats[key] = mat
    return mat


def _finish(obj, name: str, color: str, **mat_kw):
    obj.name = name
    obj.data.materials.append(material(color, **mat_kw))
    return obj


def box(name: str, loc, size, color: str = "#9a9a9a", **mat_kw):
    bpy.ops.mesh.primitive_cube_add(location=loc)
    obj = bpy.context.active_object
    obj.scale = (size[0] / 2, size[1] / 2, size[2] / 2)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return _finish(obj, name, color, **mat_kw)


def cylinder(name: str, loc, radius: float, depth: float, color: str = "#9a9a9a", **mat_kw):
    bpy.ops.mesh.primitive_cylinder_add(location=loc, radius=radius, depth=depth, vertices=32)
    return _finish(bpy.context.active_object, name, color, **mat_kw)


def sphere(name: str, loc, radius: float, color: str = "#ffffff", **mat_kw):
    bpy.ops.mesh.primitive_uv_sphere_add(location=loc, radius=radius, segments=48, ring_count=24)
    obj = bpy.context.active_object
    bpy.ops.object.shade_smooth()
    return _finish(obj, name, color, **mat_kw)


def ground(size: float = 400, color: str = "#6b7f4f"):
    bpy.ops.mesh.primitive_plane_add(size=size, location=(0, 0, 0))
    return _finish(bpy.context.active_object, "Ground", color, roughness=0.95)


def water(size: float = 400, level: float = 0.0, color: str = "#1e5f8c"):
    bpy.ops.mesh.primitive_plane_add(size=size, location=(0, 0, level))
    return _finish(bpy.context.active_object, "Water", color, roughness=0.08, metallic=0.1, alpha=0.85)


def building(name: str, loc, floors: int = 5, w: float = 12, d: float = 12, floor_h: float = 3.2, color: str = "#c8b8a0"):
    parts = []
    for i in range(floors):
        z = loc[2] + floor_h * i + floor_h / 2
        parts.append(box(f"{name}_f{i}", (loc[0], loc[1], z), (w, d, floor_h * 0.98), color))
    return parts


def dam(name: str, loc, width: float = 120, height: float = 40, base: float = 30, top: float = 8, color: str = "#b9b4a8"):
    verts = [(-width / 2, -base / 2, 0), (width / 2, -base / 2, 0), (width / 2, base / 2, 0), (-width / 2, base / 2, 0),
             (-width / 2, -top / 2, height), (width / 2, -top / 2, height), (width / 2, top / 2, height), (-width / 2, top / 2, height)]
    faces = [(0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.location = loc
    obj.data.materials.append(material(color))
    return obj


def ship(name: str, loc, length: float = 100, color: str = "#2f2f2f", cabin_color: str = "#e8e2d0"):
    hull = box(f"{name}_hull", (loc[0], loc[1], loc[2] + 4), (length, length * 0.14, 8), color)
    cabin = box(f"{name}_cabin", (loc[0] - length * 0.15, loc[1], loc[2] + 11), (length * 0.25, length * 0.1, 6), cabin_color)
    funnel = cylinder(f"{name}_funnel", (loc[0] - length * 0.12, loc[1], loc[2] + 18), length * 0.025, 10, "#222222")
    for p in (cabin, funnel):
        p.parent = hull
        p.location = Vector(p.location) - Vector(hull.location)
    return hull


def bridge(name: str, span: float = 120, height: float = 20, width: float = 10, loc=(0, 0, 0), color: str = "#8a8a8a"):
    deck = box(f"{name}_deck", (loc[0], loc[1], loc[2] + height), (span, width, 1.6), color)
    piers = [box(f"{name}_pier{i}", (loc[0] + x, loc[1], loc[2] + height / 2), (3, width * 0.8, height), color)
             for i, x in enumerate((-span / 2 + 4, 0, span / 2 - 4))]
    return deck, piers


def label(text: str, loc, size: float = 6, color: str = "#ffffff"):
    bpy.ops.object.text_add(location=loc)
    obj = bpy.context.active_object
    obj.data.body = text
    obj.data.size = size
    obj.data.align_x = "CENTER"
    obj.data.extrude = size * 0.04
    obj.data.materials.append(material(color, emission=2.0))
    obj.visible_shadow = False
    cam = bpy.context.scene.camera
    if cam:
        c = obj.constraints.new("TRACK_TO")
        c.target = cam
        c.track_axis = "TRACK_Z"
        c.up_axis = "UP_Y"
    return obj


def person(loc, height: float = 1.75, color: str = "#f2c14e"):
    body = cylinder("person_body", (loc[0], loc[1], loc[2] + height * 0.4), height * 0.12, height * 0.8, color)
    head = sphere("person_head", (loc[0], loc[1], loc[2] + height * 0.9), height * 0.1, color)
    return body, head


def keyframes(obj, path: str, frames_values: list[tuple[int, tuple | float]]):
    for frame, value in frames_values:
        setattr(obj, path, value)
        obj.keyframe_insert(data_path=path, frame=frame)


def sun(energy: float = 4.0, angle=(50, 0, 30)):
    bpy.ops.object.light_add(type="SUN", rotation=tuple(math.radians(a) for a in angle))
    bpy.context.active_object.data.energy = energy
    return bpy.context.active_object


def camera(loc, target=(0, 0, 0), lens: float = 35):
    bpy.ops.object.camera_add(location=loc)
    cam = bpy.context.active_object
    cam.data.lens = lens
    bpy.context.scene.camera = cam
    empty = bpy.data.objects.new("CamTarget", None)
    bpy.context.collection.objects.link(empty)
    empty.location = target
    c = cam.constraints.new("TRACK_TO")
    c.target = empty
    c.track_axis = "TRACK_NEGATIVE_Z"
    c.up_axis = "UP_Y"
    return cam, empty


def orbit(cam, target=(0, 0, 0), radius: float = 150, height: float = 60, start_deg: float = 0, end_deg: float = 60, frames: int | None = None):
    frames = frames or bpy.context.scene.frame_end
    for f in range(1, frames + 1, 5):
        a = math.radians(start_deg + (end_deg - start_deg) * (f - 1) / max(1, frames - 1))
        cam.location = (target[0] + radius * math.cos(a), target[1] + radius * math.sin(a), target[2] + height)
        cam.keyframe_insert(data_path="location", frame=f)


def dolly(cam, start, end, frames: int | None = None):
    frames = frames or bpy.context.scene.frame_end
    keyframes(cam, "location", [(1, start), (frames, end)])


def _show_from(obj, frame: int):
    obj.hide_render = True
    obj.keyframe_insert(data_path="hide_render", frame=max(0, frame - 1))
    obj.hide_render = False
    obj.keyframe_insert(data_path="hide_render", frame=frame)


def explosion(loc, start: int, radius: float = 60, debris: int = 60, color: str = "#ff7a1a"):
    x, y, z = loc
    fire = sphere("fireball", loc, 1.0, color, emission=6.0, alpha=0.85)
    fire.visible_shadow = False
    _show_from(fire, start)
    keyframes(fire, "scale", [(start, (0.05,) * 3), (start + 8, (radius * 0.3,) * 3), (start + 30, (radius * 0.4,) * 3), (start + 70, (0.01,) * 3)])
    keyframes(fire, "location", [(start, loc), (start + 70, (x, y, z + radius * 0.9))])
    rnd = random.Random(7)
    for i in range(7):
        puff = sphere(f"smoke{i}", loc, 1.0, "#4f4a45", roughness=1.0, alpha=0.8)
        puff.visible_shadow = False
        _show_from(puff, start + 4 + i * 2)
        top = radius * (0.4 + 0.22 * i)
        size = radius * (0.18 + 0.05 * i) * (1.6 if i == 6 else 1.0)
        keyframes(puff, "scale", [(start + 4 + i * 2, (0.05,) * 3), (start + 40 + i * 6, (size,) * 3), (start + 120, (size * 1.3,) * 3)])
        keyframes(puff, "location", [(start + 4 + i * 2, loc), (start + 40 + i * 6, (x + rnd.uniform(-3, 3), y, z + top)), (start + 120, (x, y, z + top * 1.25))])
    bpy.ops.mesh.primitive_torus_add(location=(x, y, max(0.5, z * 0.1)), major_radius=1.0, minor_radius=0.08)
    ring = bpy.context.active_object
    ring.name = "shockwave"
    ring.data.materials.append(material("#ffffff", emission=6.0, alpha=0.6))
    ring.visible_shadow = False
    _show_from(ring, start)
    keyframes(ring, "scale", [(start, (1, 1, 1)), (start + 25, (radius * 2.5, radius * 2.5, radius * 2.5)), (start + 26, (0.001,) * 3)])
    bpy.ops.object.light_add(type="POINT", location=(x, y, z + 10))
    flash = bpy.context.active_object
    flash.data.shadow_soft_size = 20
    for f, e in ((start - 1, 0), (start + 2, 5e7), (start + 30, 2e6), (start + 60, 0)):
        flash.data.energy = e
        flash.data.keyframe_insert(data_path="energy", frame=f)
    for i in range(debris):
        d = box(f"debris{i}", loc, (rnd.uniform(0.5, 2.5),) * 3, "#3a3a3a")
        _show_from(d, start)
        v = Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(0.3, 1.2))).normalized() * rnd.uniform(radius * 0.6, radius * 1.6)
        keyframes(d, "location", [(start, loc), (start + 25, tuple(Vector(loc) + v)), (start + 60, tuple(Vector(loc) + v * 1.3 - Vector((0, 0, v.z * 1.4))))])
        keyframes(d, "rotation_euler", [(start, (0, 0, 0)), (start + 60, (rnd.uniform(0, 12), rnd.uniform(0, 12), rnd.uniform(0, 12)))])
    return fire


def collapse(objs, start: int, ground_obj=None):
    scene = bpy.context.scene
    if scene.rigidbody_world is None:
        bpy.ops.rigidbody.world_add()
    scene.rigidbody_world.point_cache.frame_start = 1
    scene.rigidbody_world.point_cache.frame_end = scene.frame_end
    if ground_obj is not None:
        bpy.context.view_layer.objects.active = ground_obj
        bpy.ops.rigidbody.object_add(type="PASSIVE")
    for o in objs:
        bpy.context.view_layer.objects.active = o
        o.select_set(True)
        bpy.ops.rigidbody.object_add(type="ACTIVE")
        o.rigid_body.mass = 50
        o.rigid_body.kinematic = True
        o.keyframe_insert(data_path="rigid_body.kinematic", frame=start - 1)
        o.rigid_body.kinematic = False
        o.keyframe_insert(data_path="rigid_body.kinematic", frame=start)
        o.select_set(False)


def cutaway(obj, start: int, end: int, axis: str = "y", depth: float = 400):
    size = (depth, depth, depth)
    cutter = box(f"{obj.name}_cutter", (0, 0, 0), size, "#ffffff")
    cutter.display_type = "WIRE"
    cutter.hide_render = True
    idx = "xyz".index(axis)
    far = [0.0, 0.0, 0.0]
    far[idx] = depth
    near = [0.0, 0.0, 0.0]
    near[idx] = depth / 2
    base = Vector(obj.location)
    keyframes(cutter, "location", [(start, tuple(base + Vector(far))), (end, tuple(base + Vector(near)))])
    mod = obj.modifiers.new("cutaway", "BOOLEAN")
    mod.operation = "DIFFERENCE"
    mod.object = cutter
    return cutter


def exploded_view(objs, start: int, end: int, distance: float = 1.6, center=None):
    c = Vector(center) if center else sum((Vector(o.location) for o in objs), Vector()) / max(1, len(objs))
    for o in objs:
        p = Vector(o.location)
        keyframes(o, "location", [(start, tuple(p)), (end, tuple(c + (p - c) * distance))])


def scale_compare(items: list[tuple[str, float]], spacing: float = 1.4, color: str = "#9aa5b1", highlight: str = "#e63946"):
    x = 0.0
    tallest = max(h for _, h in items)
    objs = []
    for i, (name, h) in enumerate(items):
        w = max(tallest * 0.08, h * 0.25)
        o = box(name, (x + w / 2, 0, h / 2), (w, w, h), highlight if i == len(items) - 1 else color)
        label(f"{name} · {h:g} m", (x + w / 2, 0, h + tallest * 0.06), size=tallest * 0.04)
        objs.append(o)
        x += w * spacing + tallest * 0.05
    return objs, x


def vanish(obj, frame: int):
    for o in [obj, *obj.children_recursive]:
        o.hide_render = False
        o.keyframe_insert(data_path="hide_render", frame=max(0, frame - 1))
        o.hide_render = True
        o.keyframe_insert(data_path="hide_render", frame=frame)


def appear(obj, frame: int):
    for o in [obj, *obj.children_recursive]:
        _show_from(o, frame)


def fit_camera(cam, target, objs, margin: float = 1.25, elevation: float = 0.25):
    pts = [o.matrix_world @ Vector(c) for o in objs for c in o.bound_box]
    lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    center = (lo + hi) / 2
    size = max(hi.x - lo.x, (hi.z - lo.z) * 16 / 9)
    fov = cam.data.angle
    dist = size / 2 / math.tan(fov / 2) * margin
    target.location = center
    cam.location = (center.x, center.y - dist, center.z + dist * elevation)
    return center, dist

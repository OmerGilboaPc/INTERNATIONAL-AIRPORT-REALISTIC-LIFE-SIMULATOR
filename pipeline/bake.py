"""Cycles global illumination bake: lightmaps plus an irradiance volume of ambient cubes, for daylight, sun bounce and lamps."""
import math
import time

import bpy
import mathutils
import numpy as np

from mats import M as MATS, hexlin


def B(p):
    """three.js axes -> Blender axes."""
    p = np.asarray(p, float)
    return np.stack([p[..., 0], -p[..., 2], p[..., 1]], -1)


C4 = np.array([[1, 0, 0, 0], [0, 0, -1, 0], [0, 1, 0, 0], [0, 0, 0, 1.0]])


class Scene:
    def __init__(self, ph=None):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        self.s = s = bpy.context.scene
        s.render.engine = 'CYCLES'
        c = s.cycles
        c.device = 'CPU'
        c.max_bounces = 7
        c.diffuse_bounces = 6
        c.glossy_bounces = 2
        c.transparent_max_bounces = 24
        c.caustics_reflective = c.caustics_refractive = False
        c.use_adaptive_sampling = False
        c.sample_clamp_indirect = 8
        c.use_light_tree = True
        self.mat = {}
        self.ph = ph or {}
        self.lampobjs = []
        self.sunobj = None

    def material(self, name, tag=''):
        k = name + tag
        if k in self.mat:
            return self.mat[k]
        m = bpy.data.materials.new(k)
        m.use_nodes = True
        nt = m.node_tree
        nt.nodes.clear()
        out = nt.nodes.new('ShaderNodeOutputMaterial')
        d = MATS.get(name)
        if d and 'glass' in d and name != 'glass_frost':
            n = nt.nodes.new('ShaderNodeBsdfTransparent')
            t = 1 - d['glass'] * .9
            n.inputs[0].default_value = (t * .97, t, t * .985, 1)
        else:
            n = nt.nodes.new('ShaderNodeBsdfDiffuse')
            if name in self.ph:
                c = [min(.85, x) for x in self.ph[name]]
            elif d:
                c = [min(.82, x * (.55 if d['m'] > .5 else 1)) for x in hexlin(d['c'])]
            else:
                c = (.05, .05, .06) if name.startswith('screen') else (.45, .42, .4)
            n.inputs[0].default_value = (*c, 1)
        nt.links.new(n.outputs[0], out.inputs[0])
        if tag:
            im = nt.nodes.new('ShaderNodeTexImage')
            im.name = 'BAKE'
            nt.nodes.active = im
        self.mat[k] = m
        return m

    def mesh(self, name, P, I, mats, uv=None, tag=''):
        """mats: list of (material name, first triangle, last triangle)."""
        me = bpy.data.meshes.new(name)
        P = B(P).astype(np.float32)
        I = np.asarray(I, np.int32).reshape(-1, 3)
        n = len(I)
        me.vertices.add(len(P))
        me.vertices.foreach_set('co', P.ravel())
        me.loops.add(n * 3)
        me.loops.foreach_set('vertex_index', I.ravel())
        me.polygons.add(n)
        me.polygons.foreach_set('loop_start', np.arange(0, n * 3, 3, dtype=np.int32))
        idx = np.zeros(n, np.int32)
        for k, (mn, a, b) in enumerate(mats):
            me.materials.append(self.material(mn, tag))
            idx[a:b] = k
        me.polygons.foreach_set('material_index', idx)
        if uv is not None:
            layer = me.uv_layers.new(name='lm')
            layer.data.foreach_set('uv', np.asarray(uv, np.float32)[I.ravel()].ravel())
        me.update()
        return me

    def obj(self, me, M=None):
        o = bpy.data.objects.new(me.name, me)
        self.s.collection.objects.link(o)
        if M is not None:
            o.matrix_world = mathutils.Matrix((C4 @ M @ np.linalg.inv(C4)).tolist())
        return o

    def lamps(self, lights):
        for k, l in enumerate(lights):
            d = bpy.data.lights.new(f'L{k}', 'AREA')
            d.shape = 'RECTANGLE'
            d.size, d.size_y, d.energy, d.color = l['sx'], l['sy'], l['w'], l['c']
            o = bpy.data.objects.new(d.name, d)
            z = -B(np.array(l['d']))
            x = B(np.array(l['x']))
            x = x - z * (x @ z)
            if np.linalg.norm(x) < 1e-3:
                x = np.cross(z, (0, 0, 1.0))
            x /= np.linalg.norm(x)
            m = np.eye(4)
            m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = x, np.cross(z, x), z, B(np.array(l['p']))
            o.matrix_world = mathutils.Matrix(m.tolist())
            self.s.collection.objects.link(o)
            self.lampobjs.append(o)

    def sun(self, d, strength=math.pi, col=(1, .95, .88)):
        l = bpy.data.lights.new('sun', 'SUN')
        l.energy, l.color, l.angle = strength, col, .02
        o = bpy.data.objects.new('sun', l)
        z = B(np.array(d, float))
        o.rotation_mode = 'QUATERNION'
        o.rotation_quaternion = mathutils.Vector((z / np.linalg.norm(z)).tolist()).to_track_quat('Z', 'Y')
        self.s.collection.objects.link(o)
        self.sunobj = o

    def sky(self, on):
        w = bpy.data.worlds.get('W') or bpy.data.worlds.new('W')
        self.s.world = w
        w.use_nodes = True
        nt = w.node_tree
        nt.nodes.clear()
        out = nt.nodes.new('ShaderNodeOutputWorld')
        bg = nt.nodes.new('ShaderNodeBackground')
        nt.links.new(bg.outputs[0], out.inputs[0])
        if not on:
            bg.inputs[1].default_value = 0
            return
        tc = nt.nodes.new('ShaderNodeTexCoord')
        sep = nt.nodes.new('ShaderNodeSeparateXYZ')
        r = nt.nodes.new('ShaderNodeValToRGB')
        nt.links.new(tc.outputs['Generated'], sep.inputs[0])
        nt.links.new(sep.outputs[2], r.inputs[0])
        nt.links.new(r.outputs[0], bg.inputs[0])
        e = r.color_ramp.elements
        e[0].position, e[0].color = 0, (.92, .97, 1.05, 1)
        e[1].position, e[1].color = 1, (.45, .66, 1.05, 1)
        e.new(.25).color = (.72, .86, 1.08, 1)
        bg.inputs[1].default_value = 1

    def mode(self, which):
        for o in self.lampobjs:
            o.hide_render = which != 'lamp'
        self.sunobj.hide_render = which != 'sun'
        self.sky(which == 'sky')

    def bake(self, obj, tag, w, h, spp, which, margin=4):
        im = bpy.data.images.get('T' + tag)
        if im is None:
            im = bpy.data.images.new('T' + tag, w, h, float_buffer=True, alpha=True)
            im.colorspace_settings.name = 'Non-Color'
        for m in obj.data.materials:
            n = m.node_tree.nodes.get('BAKE')
            n.image = im
            m.node_tree.nodes.active = n
        self.mode(which)
        self.s.cycles.samples = spp
        for o in self.s.collection.objects:
            o.select_set(False)
        obj.select_set(True)
        bpy.context.view_layer.objects.active = obj
        t = time.time()
        # the sun's direct light is dynamic at runtime, so only its bounces are baked
        bpy.ops.object.bake(type='DIFFUSE', pass_filter={'INDIRECT'} if which == 'sun' else {'DIRECT', 'INDIRECT'},
                            margin=margin, margin_type='EXTEND', use_clear=True, uv_layer='lm')
        a = np.empty(w * h * 4, np.float32)
        im.pixels.foreach_get(a)
        print(f'  bake {tag} {which} {w}x{h} spp{spp}: {time.time() - t:.0f}s mean {a[::4].mean():.3f}', flush=True)
        return a.reshape(h, w, 4).copy()

    def denoise(self, a):
        """Run Blender's bundled denoiser over a float image through the compositor."""
        h, w = a.shape[:2]
        s = bpy.data.scenes.new('dn')
        im = bpy.data.images.new('dnsrc', w, h, float_buffer=True, alpha=True)
        im.colorspace_settings.name = 'Non-Color'
        im.pixels.foreach_set(a.astype(np.float32).ravel())
        im.update()
        g = bpy.data.node_groups.new('dn', 'CompositorNodeTree')
        g.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor')
        src = g.nodes.new('CompositorNodeImage')
        src.image = im
        dn = g.nodes.new('CompositorNodeDenoise')
        out = g.nodes.new('NodeGroupOutput')
        g.links.new(src.outputs[0], dn.inputs[0])
        g.links.new(dn.outputs[0], out.inputs[0])
        s.compositing_node_group = g
        s.render.use_compositing = True
        s.render.engine = 'CYCLES'
        s.cycles.samples = 1
        s.cycles.device = 'CPU'
        s.render.compositor_device = 'CPU'
        s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = w, h, 100
        s.view_settings.view_transform = 'Raw'
        s.render.image_settings.file_format = 'OPEN_EXR'
        s.render.image_settings.color_depth = '32'
        path = bpy.app.tempdir + 'dn.exr'
        s.render.filepath = path
        cam = bpy.data.objects.new('dncam', bpy.data.cameras.new('dncam'))
        s.collection.objects.link(cam)
        s.camera = cam
        bpy.ops.render.render(write_still=True, scene=s.name)
        r = bpy.data.images.load(path)
        r.colorspace_settings.name = 'Non-Color'
        b = np.empty(w * h * 4, np.float32)
        r.pixels.foreach_get(b)
        bpy.data.images.remove(r)
        bpy.data.images.remove(im)
        bpy.data.scenes.remove(s)
        bpy.data.node_groups.remove(g)
        return b.reshape(h, w, 4)

g = yb.ground(500, "#6f604a")
blocks = []
for i in range(8):
    for j in range(3):
        blocks.append(yb.box(f"c{i}_{j}", (-70 + i * 20, 0, 10 + j * 20), (19.6, 20, 19.6), "#b9b4a8"))
yb.collapse(blocks, start=10, ground_obj=g)
wave = yb.box("wave", (-190, 0, 35), (40, 90, 70), "#2a6f9e", roughness=0.1, alpha=0.85)
bpy.context.view_layer.objects.active = wave
bpy.ops.rigidbody.object_add(type="PASSIVE")
wave.rigid_body.kinematic = True
yb.keyframes(wave, "location", [(10, (-150, 0, 35)), (100, (40, 0, 35))])
cam, target = yb.camera((60, -240, 90), (0, 0, 25))
yb.dolly(cam, (60, -240, 90), (20, -200, 70))
yb.sun(3.0)

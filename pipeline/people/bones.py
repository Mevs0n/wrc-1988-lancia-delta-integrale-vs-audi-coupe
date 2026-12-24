"""The bones that the game moves: the 52 of the body. Order and parents are the same in src/world/folk.ts."""
PREFIX = 'Bip01 '
FINGERS = [f'Finger{k}{j}' for k in range(5) for j in ('', '1', '2')]
BONES = ['Pelvis', 'Spine', 'Spine1', 'Spine2', 'Neck', 'Head'] + [f'{s} {b}' for s in 'LR' for b in ['Clavicle', 'UpperArm', 'Forearm', 'Hand'] + FINGERS] + [f'{s} {b}' for s in 'LR' for b in ['Thigh', 'Calf', 'Foot', 'Toe0']]


def parent(b):
    if b == 'Pelvis': return -1
    up = dict(Spine='Pelvis', Spine1='Spine', Spine2='Spine1', Neck='Spine2', Head='Neck')
    if b in up: return BONES.index(up[b])
    s, n = b.split(' ')
    if n.startswith('Finger'): k = n[6:]; return BONES.index(f'{s} ' + ('Hand' if len(k) == 1 else 'Finger' + (k[0] if k[1] == '1' else k[0] + '1')))
    return BONES.index(dict(Clavicle='Neck', UpperArm=f'{s} Clavicle', Forearm=f'{s} UpperArm', Hand=f'{s} Forearm', Thigh='Pelvis', Calf=f'{s} Thigh', Foot=f'{s} Calf', Toe0=f'{s} Foot')[n])


PARENTS = [parent(b) for b in BONES]

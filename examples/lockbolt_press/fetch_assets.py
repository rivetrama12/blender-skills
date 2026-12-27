import json,urllib.request,os,sys
from concurrent.futures import ThreadPoolExecutor as T
UA={'User-Agent':'Mozilla/5.0'}
def get(u): return urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=60).read()
def save(u,p):
    os.makedirs(os.path.dirname(p),exist_ok=True)
    if not os.path.exists(p): open(p,'wb').write(get(u))
def job(a):
    k,n,res=a
    try:
        f=json.loads(get(f'https://api.polyhaven.com/files/{n}'))
        if k=='hdri': save(f['hdri'][res]['hdr']['url'],f'tex/{n}.hdr')
        if k=='tex':
            for m in f:
                if m in('Diffuse','Rough','nor_gl','Metal','AO') and res in f[m]: save(f[m][res]['jpg']['url'],f'tex/{n}/{m}.jpg')
        if k=='mdl':
            g=f['gltf'][res]['gltf']; save(g['url'],f'mdl/{n}/{n}.gltf')
            for q,v in g['include'].items():
                if '..' in q or q.startswith('/'): raise ValueError(q)
                save(v['url'],f'mdl/{n}/{q}')
        if k=='prev': save(f'https://cdn.polyhaven.com/asset_img/primary/{n}.png?height=300',f'prev/{n}.png')
        return n,'ok'
    except Exception as e: return n,repr(e)
J=[('prev',n,'') for n in 'industrial_workshop_foundry machine_shop_01 machine_shop_02 machine_shop_03 autoshop_01 workshop aircraft_workshop_01 empty_warehouse_01'.split()]
J+=[('hdri',n,'4k') for n in 'industrial_workshop_foundry machine_shop_01 machine_shop_02 machine_shop_03 empty_warehouse_01'.split()]
J+=[('tex',n,'2k') for n in 'concrete_floor_worn_001 garage_floor metal_plate rusty_metal_02 blue_metal_plate green_metal_rust metal_plate_02 rust_coarse_01'.split()]
J+=[('mdl',n,'1k') for n in 'barrel_03 metal_tool_chest tool_cart steel_frame_shelves_01 power_box_01 korean_fire_extinguisher_01 modular_industrial_pipes_01 utility_box_01 hand_truck old_drill_press hanging_industrial_lamp metal_toolbox'.split()]
with T(12) as p:
    for r in p.map(job,J): print(*r)

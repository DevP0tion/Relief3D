"""건물마다의 옆모습 설계. 이름 | 방식 | 앞뒤 벽 | 좌우 벽
방식(앞뒤 벽과 좌우 벽이 다르면 두 글자): A 비탈 벽(원본의 바깥 비탈이 받침까지 이어진다), B 들어간 벽 앞에 부속, C 윗단과 같은 폭의 벽을 칸칸이 파고 그 속에 부속, V 밑이 좁고 위로 벌어지는 벽
뒤의 숫자 = 윗단이 차지하는 높이(%). p 이어진 받침, f 귀퉁이 발, + 귀퉁이 기둥
벽의 낱말은 side.py의 부속 이름, 뒤의 숫자는 차지하는 폭의 비"""
T_='''
graphite-press|B34p|jack|slot2 ribs2
multi-press|B32p+|jack2 slot2 jack2|pipes2 stack2 pipes2
silicon-smelter|C34p|fire|slot vent
silicon-crucible|B32p+|fire2 vent2 fire2|slot2 pipes2 slot2
silicon-arc-furnace|B34p|coil2 slit3 coil2|slot2 cable3 slot2
kiln|BC34p|fire|stack
plastanium-compressor|B34p|jack port|elbow
phase-weaver|C38p|coil slot|fins
surge-smelter|C32p|coil2 fire3 coil2|slot2 coil2 slot2
cryofluid-mixer|B32p|cans|elbow
pyratite-mixer|B34p|cans slot|vent
blast-mixer|B34p|slot cans|drum
melter|B38p|slit|slit
separator|V34p|drum slot|slot2 fan slot2
disassembler|CB32p|slot2 crush3 slot2|pipes2 cable2 pipes2
spore-press|B36p|jack|cans
coal-centrifuge|B34p|vent fan vent|pipes slot
incinerator|C38p|fire|qlouver
slag-incinerator|B38p|slit|vent
cultivator|A|tank|pipes vent
electrolyzer|B32p+|cans2 port2 cans2|coil2 cable3 coil2
atmospheric-concentrator|B34p|cans2 fan2 cans2|pipes2 fan2 pipes2
oxidation-chamber|C32p|vent2 slit2 vent2|slot2 flange2 slot2
cyanogen-synthesizer|V32p|tank2 gauge tank2|vent2 port2 vent2
surge-crucible|V32p|slit2 fire3 slit2|coil2 slot2 coil2
carbide-crucible|B32p|slot2 fire3 slot2|fins
phase-synthesizer|C32p|coil2 rack2 coil2|vent2 port2 vent2
slag-centrifuge|B32p|pipes2 fan3 pipes2|slit
vent-condenser-bottom|B32p|vent2 slot2 vent2|pipes
electric-heater|B34p|coil|cable
slag-heater|C32p|pipes2 slit3 pipes2|fins
phase-heater|V34p|coil slot|slit
heat-redirector|B30p+|stack|fins
small-heat-redirector|C34p|hotv|fins
heat-router|B32p+|fins2 port2 fins2|stack
heat-source|B36p|slit|slit
heat-reactor|B32p+|slit2 ribs3 slit2|pipes
combustion-generator|B38p|fire|vent
steam-generator|V34p|vent fan vent|elbow
differential-generator|C32p|bott2 coil2 bott2|pipes2 slot2 pipes2
rtg-generator|C34p|fins|slot cells
solar-panel|B34f|brace|cable
solar-panel-large|B30f|brace2 cable3 brace2|rack
thorium-reactor|C34p|pipes2 safe3 pipes2|slit
impact-reactor|B32p+|coil2 gate3 coil2|cable2 coil3 cable2
battery-top|B34p|cells|cells
battery-large-top|B36p+|cells|cells2 cable2 cells2
diode|B38p|cable|cable
power-node|A|coil|term
power-node-large|A|trafo|term cable
surge-tower|V34p|coil lens coil|brace
beam-node|V38p|lens|cells
beam-tower|B32p+|coil2 lens2 coil2|cells2 lens2 cells2
beam-link|V32p|brace2 lens2 brace2|coil2 cable2 coil2
turbine-condenser|V34p|vent2 port2 vent2|vent2 fan3 vent2
chemical-combustion-chamber|C32p|jack2 slit2 jack2|vent2 pipes2 vent2
pyrolysis-generator|B32p|cans2 fire2 cans2|jack
thermal-generator|B34p|stack|vent
flux-reactor|C30p|coil2 safe3 coil2|pipes2 slit3 pipes2
neoplasia-reactor|B30p+|tank2 pipes2 tank2 pipes2 tank2|cans2 port3 cans2
power-source|A|rack|term
power-void|A|jbox|rack
mechanical-drill|B36f|jack|slot
pneumatic-drill|B36f|strut|cans
laser-drill|B32f|jack2 coil2 jack2|strut
blast-drill|B30f+|jack2 drum3 jack2|strut2 vent2 strut2
water-extractor|C36p|pipes|gauge pipes
oil-extractor|B32f+|pipes2 jack2 pipes2|jack1 drum3 jack1
impact-drill|A|jack2 brace3 jack2|strut2 cable2 strut2
eruption-drill|B30f+|strut2 drum3 strut2|jack2 port2 jack2
cliff-crusher|B34f|jack fan jack|slot
large-cliff-crusher|B32f|slot1 drum3 slot1|jack2 fan2 jack2
plasma-bore|C34p|coil slot|cable
large-plasma-bore|V32p|coil2 slot3 coil2|cans2 cable3 cans2
mechanical-pump|B38p|port|port
rotary-pump|C34p|port fan port|pipes
impulse-pump|B32p+|flange2 qmotor3 flange2|pipes
reinforced-pump|A|flange|pipes
liquid-router|B38p|port|port
liquid-container|C34p|tank|gauge flange
liquid-tank|V32p|flange2 tank4 flange2|pipes2 gauge pipes2
reinforced-liquid-router|V36p|port|gauge
reinforced-liquid-container|B34p+|port|tank
reinforced-liquid-tank|C32p|tank2 port2 tank2|gauge2 tank2 gauge2
liquid-source|C36p|tank|flange
liquid-void|V36p|flange|slit
bridge-conduit|V36p|flange|pipes
reinforced-bridge-conduit|B38p|port|port
phase-conduit|A|bcoil|port
reinforced-liquid-junction|B38p|port|port
bridge-conveyor|V36p|slot|brace
phase-conveyor|B36p|coil|slot
junction|B34p+|slot|slot
sorter|C34p|slot|rack
inverted-sorter|V34p|slot|rack
overflow-gate|B36p|slot|slot
underflow-gate|B36p|slot|slot
router|B36p|slot|slot
distributor|B34p|slot slot|slot slot
duct-router|B36p|slot|slot
duct-unloader|B36p|slot|vent
underflow-duct|B36p|slot|slot
surge-router|B38p|coil|slot
mass-driver-base|B32p+|coil2 slot2 coil2|stack2 cable2 stack2
payload-mass-driver-base|C32p|coil2 roll3 coil2|trafo
large-payload-mass-driver-base|B30p+|coil2 ribs1 roll3 ribs1 coil2|cable2 cans3 cable2
unit-cargo-loader|V32p|vent gate3 vent|roll2 slot2 roll2
unit-cargo-unload-point|B36p|slot|roll
vault|C30p|panel safe2 panel|door door
container|C32p|door|qcrate qcrate
reinforced-vault|V30p|armor safe2 armor|panel panel
reinforced-container|C32p|gate|qcrate
unloader|V34p|bchute|roll
item-source|C34p|bchute|qcrate qcrate
item-void|A|bchute|slit
landing-pad|B30f+|strut2 door3 strut2|cans2 vent2 cans2
launch-pad|B30f|strut2 vent2 strut2|cable
advanced-launch-pad|V30p|strut2 cans3 strut2|vent2 gate3 vent2
interplanetary-accelerator|B28p+|coil2 gate3 coil2 vent2 coil2 gate3 coil2|fins2 cable3 fins2 cable3 fins2
core-shard|C30p|vent2 gate3 vent2|rack2 pipes2 rack2
core-foundation|V30p|qcrate2 gate3 qcrate2|cans2 rack3 cans2
core-nucleus|B28p+|ribs1 vent2 gate3 vent2 ribs1|cans2 stack2 port2 stack2 cans2
core-bastion|V30p|armor gate3 armor|panel2 vent2 panel2
core-citadel|C28p|panel2 gate3 panel2|armor rack3 armor
core-acropolis|B28p+|ribs1 panel2 gate3 panel2 ribs1|vent2 rack2 vent2 rack2 vent2
ground-factory|C32p|panel2 gate4 panel2|strut2 cable3 strut2
air-factory|B32p|fan2 gate3 fan2|cans2 vent3 cans2
naval-factory|V32p|port2 gate3 port2|pipes2 tank3 pipes2
additive-reconstructor|C32p|brace2 gate3 brace2|rack2 jack2 rack2
multiplicative-reconstructor|B30p+|jack2 vent2 rack3 vent2 jack2|brace2 cable3 brace2
exponential-reconstructor|B28p+|strut2 stack2 cans2 rack3 cans2 stack2 strut2|brace2 coil2 vent2 coil2 brace2
tetrative-reconstructor|B28p+|strut2 fins2 coil2 rack3 gate4 rack3 coil2 fins2 strut2|brace2 cans2 vent2 cable3 vent2 cans2 brace2
tank-fabricator|C32p|armor2 gate3 armor2|vent2 cable2 vent2
ship-fabricator|V32p|drum2 gate3 drum2|fan2 cable3 fan2
mech-fabricator|B32p+|strut2 gate3 strut2|rack2 vent2 rack2
tank-refabricator|B32p+|jack2 gate3 jack2|roll2 cable3 roll2
ship-refabricator|C32p|cans2 gate3 cans2|vent2 rack3 vent2
mech-refabricator|V32p|rack2 gate3 rack2|coil2 brace3 coil2
prime-refabricator|B30p+|coil2 rack3 ribs1 rack3 coil2|jack2 vent2 cable3 vent2 jack2
tank-assembler|A|panel2 roll3 gate4 roll3 panel2|vent2 cable3 vent2
ship-assembler|B28p+|brace2 fan3 gate4 fan3 brace2|cans2 cable3 cans2
mech-assembler|B28p+|brace2 strut3 gate4 strut3 brace2|rack2 cable3 rack2
basic-assembler-module|C30p|cable2 coil2 rack3 coil2 cable2|vent2 stack2 vent2
repair-point-base|A|coil|vent
unit-repair-tower|V34p|cans|coil
payload-loader|C32p|slot2 roll3 slot2|jack
payload-unloader|V32p|roll2 slot3 roll2|jack
constructor|B32p+|strut2 rack3 strut2|slot2 cable3 slot2
large-constructor|B30p+|strut2 slot2 drum3 slot2 strut2|rack2 cable3 rack2
deconstructor|C30p|fan2 slot3 fan2|jack2 vent2 jack2
small-deconstructor|V32p|crush3 slot2 crush3|jack2 vent2 jack2
payload-source|B30p+|roll2 rack3 roll2|coil2 cable3 coil2
payload-void|B30p+|roll2 fan3 roll2|coil2 cable3 coil2
mender|V36p|lens|coil
mend-projector|C34p|coil lens|vent
overdrive-projector|V34p|coil fan|coil
overdrive-dome|B32p+|trafo2 fins3 trafo2|rack2 cable2 rack2
force-projector|C32p|coil2 panel3 coil2|fins
regen-projector|B32p|tank2 coil2 tank2|pipes
shield-projector|V32p|coil2 lens2 coil2|panel
large-shield-projector|B30p+|ribs1 coil2 panel3 coil2 ribs1|fins2 cable3 fins2
shockwave-tower|V32p|trafo2 brace3 trafo2|coil
illuminator|A|lens|cable
radar-base|B38p|cable|rack
build-tower-base|B32p+|pipes2 port2 pipes2|vent2 door2 vent2
micro-processor|C38p|rack|cable
logic-processor|B34p|stack rack|cable
hyper-processor|V32p|stack2 rack3 stack2|fan2 cable3 fan2
memory-cell|B38p|rack|rack
memory-bank|B34p|rack|stack
logic-display|C32p|rack2 cable2 rack2|vent
large-logic-display|B28p+|rack2 cable2 rack2 cable2 rack2|vent2 stack2 vent2
message|B36p|cable|stack
reinforced-message|B36p+|cable|panel
switch|B38p|cable|cable
world-cell|B38p|rack|rack
world-message|B36p|rack|cable
world-processor|V36p|qcards|rack
world-switch|B38p|cable|rack
canvas|C32p|panel panel|qlouver
large-canvas|C32p|panel cable panel|panel panel
block-1|A|armor|armor
block-2|C32p|panel panel|slab slab
block-3|A|panel2 vent2 panel2|vent
block-4|B30p+|ribs1 panel2 vent2 panel2 ribs1|panel2 cable2 panel2
reinforced-block-2|B32p+|panel|ribs
reinforced-block-3|B32p+|panel panel|ribs1 vent3 ribs1
reinforced-block-4|B30p+|ribs1 panel2 ribs1 panel2 ribs1|panel2 stack2 panel2
reinforced-block-5|B30p+|panel2 ribs1 vent3 ribs1 panel2|ribs1 panel2 cable3 panel2 ribs1
target-dummy|C34p|brace|panel
thruster|A|cans2 drum3 cans2|pipes2 fan2 pipes2
scrap-wall-gigantic|A|pipes vent2 drum3 slot2|drum2 fan2 pipes
copper-wall|A|armor|armor
copper-wall-large|B32p+|armor|armor
titanium-wall|B34p|ribs1 panel2 ribs1|ribs1 panel2 ribs1
titanium-wall-large|C32p|slab slab|slab slab
thorium-wall|A|slab|slab
thorium-wall-large|B32p+|ribs1 panel3 ribs1|ribs1 panel3 ribs1
plastanium-wall|C34p|bins|bins
plastanium-wall-large|B32p|stack|stack
phase-wall|B34p|slit|slit
phase-wall-large|B32p|slit|slit
surge-wall|V34p|binsul|binsul
surge-wall-large|B32p|cable|cable
beryllium-wall|C34p|pilled|pilled
beryllium-wall-large|B32p+|armor|armor
tungsten-wall|A|facet|facet
tungsten-wall-large|B32p+|ribs1 armor3 ribs1|ribs1 armor3 ribs1
carbide-wall|B34p|ribs1 armor2 ribs1|ribs1 armor2 ribs1
carbide-wall-large|B32p+|armor|armor
reinforced-surge-wall|B34p|cable|cable
reinforced-surge-wall-large|V32p|binsul binsul|binsul binsul
shielded-wall|B32p+|ribs1 coil2 ribs1|panel
door|B34p|gate|gate
door-large|B32p+|gate|gate
blast-door|B32p+|gate|gate
'''
PLAN={}
import re as _re
row=lambda s:[(m.group(1),float(m.group(2) or 1)) for m in _re.finditer(r'([a-z]+)(\d*)',s)]
def plan(*lines):
    """표의 줄을 더하거나 바꾼다: plan('vault|B30p+|ribs1 safe2 ribs1|door door')"""
    for l in lines:
        a=[x.strip() for x in l.split('|')]; m=_re.match(r'([ABCV]{1,2})(\d*)([pfn]?)(\+?)',a[1]); PLAN[a[0]]=dict(st=m.group(1),sh=float(m.group(2) or 34)/100,foot=m.group(3) or 'p',post=bool(m.group(4)),F=row(a[2]),S=row(a[3]))
plan(*T_.strip().split('\n'))

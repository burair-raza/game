import pygame, sys, math
from pygame.math import Vector2

# ===============================================================
# SETTINGS
# ===============================================================
WIDTH, HEIGHT = 800, 600
FOV = math.pi/3
HALF_FOV = FOV/2
NUM_RAYS = 120
DELTA_ANGLE = FOV/NUM_RAYS
MAX_DEPTH = 20
WALL_SCALE = 64
MAP_W, MAP_H = 10,10

# ===============================================================
# SIMPLE MAP
# ===============================================================
GAME_MAP = [
    "1111111111",
    "1000000001",
    "1011101101",
    "1000000001",
    "1011110101",
    "1000000001",
    "1010101101",
    "1000000001",
    "1000000001",
    "1111111111"
]

pygame.init()
screen = pygame.display.set_mode((WIDTH, HEIGHT))
clock = pygame.time.Clock()

# ---------------------------------------------------------------
# INIT SOUND
# ---------------------------------------------------------------
pygame.mixer.init()
try: ENERGY_SWORD_SOUND = pygame.mixer.Sound(r"..\sounds\energy_sword.wav")
except: ENERGY_SWORD_SOUND=None
try: DOOM_SHOT_SOUND = pygame.mixer.Sound(r"..\sounds\doom_weapon.wav")
except: DOOM_SHOT_SOUND=None

# ===============================================================
# TEXTURES
# ===============================================================
def create_wall_texture(color1,color2):
    surf = pygame.Surface((64,64))
    for y in range(64):
        for x in range(64):
            if (x//8 + y//8) % 2==0: surf.set_at((x,y),color1)
            else: surf.set_at((x,y),color2)
    return surf

WALL_TEXTURES = {
    "1": create_wall_texture((180,0,0),(120,0,0)),
    "2": create_wall_texture((0,0,180),(0,0,120)),
    "3": create_wall_texture((0,180,0),(0,120,0))
}

FLOOR_TEXTURE = create_wall_texture((50,50,50),(80,80,80))
CEILING_TEXTURE = create_wall_texture((100,100,100),(130,130,130))

# ===============================================================
# PLAYER
# ===============================================================
class Player:
    def __init__(self,x,y,angle):
        self.x,self.y=x,y
        self.angle=angle
        self.health=100
        self.skin_index=0
        self.weapon_index=0
        self.vehicle_mode=False

    def move(self,dt):
        keys=pygame.key.get_pressed()
        speed=0.05*dt
        if self.vehicle_mode: speed*=2

        dx=math.cos(self.angle)*speed
        dy=math.sin(self.angle)*speed

        if keys[pygame.K_w]:
            if GAME_MAP[int(self.y+dy)][int(self.x+dx)]=="0":
                self.x+=dx; self.y+=dy
        if keys[pygame.K_s]:
            if GAME_MAP[int(self.y-dy)][int(self.x-dx)]=="0":
                self.x-=dx; self.y-=dy
        if keys[pygame.K_a]:
            ax=math.cos(self.angle-math.pi/2)*speed
            ay=math.sin(self.angle-math.pi/2)*speed
            if GAME_MAP[int(self.y+ay)][int(self.x+ax)]=="0":
                self.x+=ax; self.y+=ay
        if keys[pygame.K_d]:
            ax=math.cos(self.angle+math.pi/2)*speed
            ay=math.sin(self.angle+math.pi/2)*speed
            if GAME_MAP[int(self.y+ay)][int(self.x+ax)]=="0":
                self.x+=ax; self.y+=ay

    def rotate(self, mx):
        self.angle += mx*0.003

player = Player(2,2,0)

# ===============================================================
# PLAYER SKINS
# ===============================================================
PLAYER_SKINS=[]
for col in [(0,255,0),(0,0,255),(255,255,0)]:
    s=pygame.Surface((32,32))
    pygame.draw.rect(s,col,(0,0,32,32))
    pygame.draw.line(s,(255,255,255),(0,0),(31,31),2)
    PLAYER_SKINS.append(s)

# ===============================================================
# ENERGY SWORD FRAMES
# ===============================================================
ENERGY_SWORD_FRAMES=[]
for i in range(3):
    surf=pygame.Surface((32,64),pygame.SRCALPHA)
    pygame.draw.rect(surf,(0,255,255,200),(i*4,0,8,64))
    ENERGY_SWORD_FRAMES.append(surf)

# ===============================================================
# WEAPONS
# ===============================================================
class Weapon:
    def __init__(self,name,damage,cooldown,type="hitscan",frames=None):
        self.name=name
        self.damage=damage
        self.cooldown=cooldown
        self.type=type
        self.frames=frames
        self.last_fire=0

WEAPONS=[
Weapon("Combat Shotgun",10,0.5,"hitscan"),
Weapon("Heavy Cannon",8,0.3,"hitscan"),
Weapon("Rocket Launcher",30,1.0,"projectile"),
Weapon("Ballista",50,1.5,"projectile"),
Weapon("Plasma Rifle",12,0.2,"hitscan"),
Weapon("Chaingun",5,0.1,"hitscan"),
Weapon("Super Shotgun",15,0.7,"hitscan"),
Weapon("BFG",100,3.0,"projectile"),
Weapon("Chainsaw",999,5.0,"melee"),
Weapon("Energy Sword",25,0.4,"melee",frames=ENERGY_SWORD_FRAMES)
]

# ===============================================================
# PROJECTILES
# ===============================================================
class Projectile:
    def __init__(self,x,y,angle,speed,damage,type="hitscan"):
        self.x,self.y=x,y
        self.angle=angle
        self.speed=speed
        self.damage=damage
        self.type=type
        self.alive=True
        self.glow_phase=0

    def update(self):
        self.x+=math.cos(self.angle)*self.speed*5
        self.y+=math.sin(self.angle)*self.speed*5
        self.glow_phase=(self.glow_phase+1)%20

        if GAME_MAP[int(self.y)][int(self.x)]=="1":
            self.alive=False

projectiles=[]

# ===============================================================
# ENEMIES
# ===============================================================
class Enemy:
    def __init__(self,x,y,hp=20,tamed=False,titan=False):
        self.x,self.y=x,y
        self.hp=hp
        self.tamed=tamed
        self.titan=titan
        self.sprite = pygame.Surface((32,32),pygame.SRCALPHA)
        color=(0,255,0) if tamed else (255,0,0)
        if titan: color=(128,0,128)
        pygame.draw.rect(self.sprite,color,(0,0,32,32))
        pygame.draw.line(self.sprite,(255,255,255),(0,0),(31,31),2)

    def update(self,player):
        dx=player.x-self.x
        dy=player.y-self.y
        dist=math.hypot(dx,dy)
        if not self.tamed and dist>0.1:
            step=0.02 if not self.titan else 0.01
            self.x+=dx/dist*step
            self.y+=dy/dist*step

enemies=[Enemy(5,5),Enemy(6,6)]

# ===============================================================
# FIRE WEAPON
# ===============================================================
def fire_weapon(player):
    weapon=WEAPONS[player.weapon_index]
    if weapon.last_fire>0: return
    if weapon.type=="melee" and weapon.frames and ENERGY_SWORD_SOUND:
        ENERGY_SWORD_SOUND.play()
    elif weapon.type in ("hitscan","projectile") and DOOM_SHOT_SOUND:
        DOOM_SHOT_SOUND.play()
    weapon.last_fire=weapon.cooldown

    if weapon.type=="hitscan":
        for e in enemies[:]:
            if Vector2(e.x-player.x,e.y-player.y).length()<2.0:
                e.hp-=weapon.damage
                if e.hp<=0: enemies.remove(e)
    elif weapon.type=="projectile":
        projectiles.append(Projectile(player.x,player.y,player.angle,0.1,weapon.damage,"projectile"))
    elif weapon.type=="melee":
        for e in enemies[:]:
            if Vector2(e.x-player.x,e.y-player.y).length()<1.0:
                e.hp-=weapon.damage
                if e.hp<=0: enemies.remove(e)

# ===============================================================
# RAYCAST
# ===============================================================
def cast_ray(px,py,angle):
    sin_a=math.sin(angle)
    cos_a=math.cos(angle)
    for depth in range(1,MAX_DEPTH*10):
        x=px+cos_a*depth*0.1
        y=py+sin_a*depth*0.1
        if not (0<=int(x)<MAP_W and 0<=int(y)<MAP_H): return depth,"1","1"
        cell=GAME_MAP[int(y)][int(x)]
        if cell!="0": return depth,0,cell
    return MAX_DEPTH,0,"1"

# ===============================================================
# FLOOR AND CEILING
# ===============================================================
def draw_floor_ceiling():
    for y in range(HEIGHT//2, HEIGHT):
        for x in range(WIDTH):
            perspective = HEIGHT/(2*(y-HEIGHT/2)+0.0001)
            fx = int((player.x + math.cos(player.angle + (x-WIDTH/2)/WIDTH*FOV) * perspective)*8) % 64
            fy = int((player.y + math.sin(player.angle + (x-WIDTH/2)/WIDTH*FOV) * perspective)*8) % 64
            screen.set_at((x,y), FLOOR_TEXTURE.get_at((fx,fy)))
            screen.set_at((x,HEIGHT-1-y), CEILING_TEXTURE.get_at((fx,fy)))

# ===============================================================
# UPDATE PROJECTILES
# ===============================================================
def update_projectiles():
    for p in projectiles[:]:
        p.update()
        for e in enemies[:]:
            if Vector2(p.x-e.x,p.y-e.y).length()<0.5:
                e.hp-=p.damage
                if e.hp<=0: enemies.remove(e)
                p.alive=False
        if not p.alive: projectiles.remove(p)

# ===============================================================
# SUMMON TITAN
# ===============================================================
titan_summoned=False
def summon_titan():
    global titan_summoned
    if titan_summoned: return
    enemies.append(Enemy(player.x+2,player.y+2,200,titan=True))
    titan_summoned=True

# ===============================================================
# WEAPON SWITCH
# ===============================================================
KEY_WEAPONS=[pygame.K_1,pygame.K_2,pygame.K_3,pygame.K_4,pygame.K_5,
             pygame.K_6,pygame.K_7,pygame.K_8,pygame.K_9,pygame.K_0]
def switch_weapon(index):
    if 0<=index<len(WEAPONS): player.weapon_index=index

# ===============================================================
# RENDER
# ===============================================================
energy_sword_frame=0
energy_sword_timer=0
SWING_SPEED=0.3

def render(player):
    draw_floor_ceiling()
    # walls
    ray_angle = player.angle-HALF_FOV
    for ray in range(NUM_RAYS):
        depth,tx,cell=cast_ray(player.x,player.y,ray_angle)
        depth*=math.cos(player.angle-ray_angle)
        proj_height=min(int(WALL_SCALE/(depth+0.0001)*300),HEIGHT)
        tex=WALL_TEXTURES.get(cell,WALL_TEXTURES["1"])
        color=tex.get_at((0,0))
        shade = 255/(1+depth*0.1)
        color = tuple(min(255,int(c*shade/255)) for c in color)
        pygame.draw.rect(screen,color,(ray*(WIDTH//NUM_RAYS),HEIGHT//2-proj_height//2,(WIDTH//NUM_RAYS)+1, proj_height))
        ray_angle+=DELTA_ANGLE

    # projectiles
    for p in projectiles:
        px=int(p.x/MAP_W*WIDTH)
        py=int(p.y/MAP_H*HEIGHT)
        glow=200+int(55*math.sin(p.glow_phase/2))
        pygame.draw.circle(screen,(glow,glow,0),(px,py),4)

    # enemies (depth-sorted)
    sorted_enemies = sorted(enemies, key=lambda e: math.hypot(e.x-player.x, e.y-player.y), reverse=True)
    for e in sorted_enemies:
        dx=e.x-player.x
        dy=e.y-player.y
        distance=math.hypot(dx,dy)
        if distance<0.0001: distance=0.0001
        sprite_scale=min(64/distance*2,64)
        sprite_scaled=pygame.transform.scale(e.sprite,(int(sprite_scale),int(sprite_scale)))
        ex=int(WIDTH/2 + (dx*32) - sprite_scale/2)
        ey=int(HEIGHT/2 - sprite_scale/2)
        screen.blit(sprite_scaled,(ex,ey))
        max_hp=200 if e.titan else 20
        ratio=max(0,e.hp)/max_hp
        bar_width=40 if e.titan else 20
        pygame.draw.rect(screen,(50,50,50),(ex-bar_width//2,ey-20,bar_width,4))
        pygame.draw.rect(screen,(0,255,0),(ex-bar_width//2,ey-20,int(bar_width*ratio),4))

    # weapon
    weapon=WEAPONS[player.weapon_index]
    if weapon.type=="melee" and weapon.frames:
        frame=weapon.frames[energy_sword_frame%len(weapon.frames)]
        screen.blit(frame,(WIDTH//2-16,HEIGHT-64))
    else:
        screen.blit(PLAYER_SKINS[player.skin_index],(WIDTH//2-16,HEIGHT-64))

    # HUD
    font=pygame.font.SysFont(None,24)
    hud=font.render(f"HP: {player.health} | Weapon: {weapon.name}",True,(255,255,255))
    screen.blit(hud,(10,10))
    pygame.draw.rect(screen,(50,50,50),(10,30,100,10))
    pygame.draw.rect(screen,(0,255,0),(10,30,max(0,min(player.health,100)),10))
    pygame.display.flip()

# ===============================================================
# UPDATE ENEMIES
# ===============================================================
def update_enemies():
    for e in enemies: e.update(player)

# ===============================================================
# MAIN LOOP
# ===============================================================
pygame.mouse.set_visible(False)
pygame.event.set_grab(True)
running=True
while running:
    dt=clock.tick(60)/16
    mx,my=pygame.mouse.get_rel()
    for event in pygame.event.get():
        if event.type==pygame.QUIT: running=False
        if event.type==pygame.KEYDOWN:
            if event.key==pygame.K_ESCAPE: running=False
            if event.key in KEY_WEAPONS: switch_weapon(KEY_WEAPONS.index(event.key))
            if event.key==pygame.K_e: summon_titan()
            if event.key==pygame.K_q: player.vehicle_mode=not player.vehicle_mode
            if event.key==pygame.K_TAB: player.skin_index=(player.skin_index+1)%len(PLAYER_SKINS)
        if event.type==pygame.MOUSEBUTTONDOWN:
            fire_weapon(player)
            w=WEAPONS[player.weapon_index]
            if w.type=="melee" and w.frames: energy_sword_frame=0; energy_sword_timer=0

    player.move(dt)
    player.rotate(mx)
    update_projectiles()
    update_enemies()

    weapon = WEAPONS[player.weapon_index]
    if weapon.type=="melee" and weapon.frames:
        energy_sword_timer+=dt
        if energy_sword_timer>SWING_SPEED:
            energy_sword_frame+=1
            energy_sword_timer=0
            if energy_sword_frame>=len(weapon.frames): energy_sword_frame=0

    render(player)

pygame.quit()
sys.exit()
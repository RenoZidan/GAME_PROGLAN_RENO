import pyglem
import pyglet
import gesture
import time
import math

# Inisialisasi Window
pyglem.InitPyglem(width=640, height=480, fps=120)

#HELPER, SPRITE, & AUDIO
def create_sprite(path, scale=1.0):
    s = pyglem.Sprite()
    s.Load(path, pyglem.AnchorX.Center, pyglem.AnchorY.Center)
    s.scale = scale
    return s

#AUDIO
sfx_click = pyglet.media.load("click.wav", streaming=False)
sfx_aman = pyglet.media.load("aman.wav", streaming=False)
sfx_gagal = pyglet.media.load("gagal.wav", streaming=False)
sfx_gameover = pyglet.media.load("gameOver.wav", streaming=False)
sfx_win = pyglet.media.load("win.wav", streaming=False) # TAMBAHAN: Audio menang

bgm = pyglet.media.load("background.wav", streaming=True)
bgm_player = pyglet.media.Player()
bgm_player.queue(bgm)
bgm_player.loop = True # Looping musik background

#SPRITE
bg = create_sprite("meja.jpg", 0.19)
bg.x, bg.y = 320, 240
bg.Draw()

cursor_idle = create_sprite("cursor.png", 0.09)
cursor_click = create_sprite("cursorClick.png", 0.09)
cursor_idle.Draw()
cursor_click.Draw()
cursor_click.scale = 0.0

btn_start = create_sprite("startButton.png", 0.3)
btn_start.x, btn_start.y = 320, 240
btn_start_base_y = 240
btn_start.Draw()

panci = create_sprite("panci.png", 0.09)
wadah = create_sprite("wadahTelur.png", 0.3)
bar_waktu = create_sprite("barWaktu.png", 0.4)
indikator = create_sprite("indikator.png", 0.3)

telur = create_sprite("telur.png", 3.0)
telur_aman = create_sprite("telurAman.png", 3.0)
telur_gagal = create_sprite("telurGagal.png", 3.0)

#UI NYAWA
ui_eggs = []
for i in range(5):
    egg = create_sprite("telur.png", 1)  # Scale lebih kecil untuk UI
    egg.x = 600 - (i * 35) 
    egg.y = 440
    ui_eggs.append(egg)

#GAMESTATE
game_state = "MENU"
state_timer = 0.0
app_start_time = time.time()  

current_cursor_x = 320.0
current_cursor_y = 240.0
smooth_factor = 0.15
prev_clicked = False
indikator_speed = 4.0 

#STATUS GAME
aman_count = 0
gagal_count = 0
rounds = 0

def reset_game_stats():
    global aman_count, gagal_count, rounds
    aman_count = 0
    gagal_count = 0
    rounds = 0
    # Munculkan kembali 5 UI telur di kanan atas
    for egg in ui_eggs:
        egg.Draw()

def change_state(new_state):
    global game_state, state_timer, indikator_speed
    game_state = new_state
    state_timer = time.time()
    
    if new_state == "MENU":
        btn_start.y = btn_start_base_y
        btn_start.Draw()
        bgm_player.pause()  # Matikan BGM saat kembali ke start
        
    elif new_state == "TRANSITION":
        # Reset score dan nyawa setiap kali tombol start ditekan
        reset_game_stats() 
        
        panci.x, panci.y = 160, -100
        wadah.x, wadah.y = 480, -100
        panci.Draw()
        wadah.Draw()
        bar_waktu.x, bar_waktu.y = 320, 420
        bar_waktu.Draw()
        
        # Mulai putar BGM
        bgm_player.play()
        
    elif new_state == "PLAYING":
        indikator.x, indikator.y = 200, 420 
        indikator.Draw()
        telur.x, telur.y = 160, 280
        telur.Draw()
        indikator_speed = abs(indikator_speed) # Selalu mulai bergerak ke kanan


#GAME LOOP
@pyglem.OnUpdate
def Update():
    global current_cursor_x, current_cursor_y, prev_clicked
    global game_state, aman_count, gagal_count, rounds, indikator_speed, app_start_time

    #TRACK CURSOR
    target_x, target_y = gesture.hands["Right"]["fingers_position"]["Palm"]
    current_cursor_x += (target_x - current_cursor_x) * smooth_factor
    current_cursor_y += (target_y - current_cursor_y) * smooth_factor

    cursor_idle.x = int(current_cursor_x)
    cursor_idle.y = int(current_cursor_y)
    cursor_click.x = int(current_cursor_x)
    cursor_click.y = int(current_cursor_y)

    #DETECT CLICK
    index_state = gesture.hands["Right"]["fingers"]["Index"]
    is_clicked = (index_state == "DOWN")
    just_clicked = is_clicked and not prev_clicked
    prev_clicked = is_clicked

    if just_clicked:
        sfx_click.play()

    if is_clicked:
        cursor_idle.scale = 0.0
        cursor_click.scale = 0.09
    else:
        cursor_idle.scale = 0.09
        cursor_click.scale = 0.0

    #GAME STATE LOGIC
    if game_state == "MENU":
        if time.time() - app_start_time > 2.0:
            dist = math.hypot(current_cursor_x - btn_start.x, current_cursor_y - btn_start_base_y)
            if dist < 80:
                btn_start.y = btn_start_base_y + 15
                if just_clicked:
                    change_state("TRANSITION")
            else:
                btn_start.y = btn_start_base_y
            
    elif game_state == "TRANSITION":
        btn_start.y += 10
        if panci.y < 150:
            panci.y += 5
            wadah.y += 5
        if btn_start.y > 600:
            btn_start.UnDraw()
            change_state("WAITING")
            
    elif game_state == "WAITING":
        if time.time() - state_timer > 1.0:
            change_state("PLAYING")
            
    elif game_state == "PLAYING":
        indikator.x += indikator_speed
        
        if indikator.x > 440:
            indikator_speed = -abs(indikator_speed)
        elif indikator.x < 200:
            indikator_speed = abs(indikator_speed)
            
        if just_clicked:
            dist_center = abs(indikator.x - 320)
            
            telur.UnDraw()
            indikator.UnDraw()
            
            if dist_center <= 30:
                telur_aman.x, telur_aman.y = telur.x, telur.y
                telur_aman.Draw()
                sfx_aman.play()
                aman_count += 1
            else:
                telur_gagal.x, telur_gagal.y = telur.x, telur.y
                telur_gagal.Draw()
                sfx_gagal.play()
                gagal_count += 1
                
            # Hilangkan satu icon telur di UI setiap kali player memecahkannya
            ui_eggs[rounds].UnDraw()
            rounds += 1
                
            change_state("RESULT")
            
    elif game_state == "RESULT":
        if time.time() - state_timer > 1.5:
            telur_aman.UnDraw()
            telur_gagal.UnDraw()
            
            # Jika sudah mencapai 5 ronde, tentukan menang / kalah
            if rounds >= 5:
                panci.UnDraw()
                wadah.UnDraw()
                bar_waktu.UnDraw()
                
                # Cek Kondisi Menang / Kalah
                if aman_count > gagal_count:
                    sfx_win.play()
                else:
                    sfx_gameover.play()
                
                app_start_time = time.time() # Reset delay 2 detik
                change_state("MENU")
            else:
                change_state("WAITING")

pyglem.Run()
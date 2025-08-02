import math  # usado para funções matemáticas (ex: seno para movimento de inimigos voadores)
import random  # pode ser usado para comportamentos aleatórios (embora não usado aqui)
from pygame import Rect  # utilizado para definir áreas retangulares para colisão

# Dimensões da janela do jogo
WIDTH = 800
HEIGHT = 600

# Estado atual do jogo (menu, jogando, vitória, etc.)
game_state = "menu"
music_on = True  # controle do som de fundo

# Variáveis globais
hero = None
enemies = []  # lista de inimigos
buttons = []  # lista de botões no menu
platforms = []  # lista de plataformas
portal = None  # portal de saída/final da fase

# Listas de imagens para animação
hero_idle_images = ["hero_idle_0", "hero_idle_1"]
hero_run_images = ["hero_run_0", "hero_run_1"]
enemy_move_images = ["enemy_move_0", "enemy_move_1"]
enemy_flying_images = ["enemy_fly_0", "enemy_fly_1"]
portal_images = ["portal_0", "portal_1", "portal_2", "portal_3"]

# Classe do personagem principal
class Hero:
    def __init__(self, pos):
        self.x, self.y = pos  # posição inicial
        self.vx = 0  # velocidade horizontal
        self.vy = 0  # velocidade vertical
        self.on_ground = False  # está tocando o chão?
        self.frame = 0  # controle de animação
        self.image_list = hero_idle_images  # lista de imagens usadas na animação
        self.actor = Actor(self.image_list[0], (self.x, self.y))  # ator representando o herói
        self.width = 32
        self.height = 64
        self.rect = Rect(self.x - self.width//2, self.y - self.height//2, self.width, self.height)  # retângulo de colisão
        self.max_health = 3
        self.health = self.max_health
        self.invincible = False  # estado de invencibilidade após levar dano
        self.invincible_time = 0  # tempo restante de invencibilidade
        self.facing_right = True  # direção em que o herói está virado
        self.actor.angle = 0
        self.score = 0  # pontuação do jogador

    def update(self):
        # Contador de invencibilidade
        if self.invincible:
            self.invincible_time -= 1
            if self.invincible_time <= 0:
                self.invincible = False

        # Movimento horizontal
        self.vx = 0
        if keyboard.left:
            self.vx = -3
            self.facing_right = False
        elif keyboard.right:
            self.vx = 3
            self.facing_right = True

        # Pulo
        if self.on_ground and keyboard.space:
            self.vy = -14
            if music_on and sounds.jump:
                sounds.jump.play()

        # Atualiza posição horizontal e checa colisões com plataformas
        self.x += self.vx
        self.rect.x = self.x - 16
        for platform in platforms:
            if self.rect.colliderect(platform.rect):
                if self.vx > 0:
                    self.rect.right = platform.rect.left
                elif self.vx < 0:
                    self.rect.left = platform.rect.right
                self.x = self.rect.centerx

        # Gravidade e movimento vertical
        self.vy += 0.5
        self.y += self.vy
        self.rect.y = self.y - self.height // 2
        self.on_ground = False

        # Checa colisão vertical com plataformas (de cima e de baixo)
        for platform in platforms:
            if (self.rect.right > platform.rect.left and 
                self.rect.left < platform.rect.right):
                
                # Colisão por cima
                if (self.vy >= 0 and
                    self.rect.bottom >= platform.rect.top and
                    self.rect.top < platform.rect.top):
                    self.y = platform.rect.top - (self.height // 2)
                    self.rect.bottom = platform.rect.top
                    self.vy = 0
                    self.on_ground = True
                    break
                # Colisão por baixo
                elif (self.vy < 0 and
                      self.rect.top <= platform.rect.bottom and
                      self.rect.bottom > platform.rect.bottom):
                    self.y = platform.rect.bottom + (self.height // 2)
                    self.rect.top = platform.rect.bottom
                    self.vy = 0

        # Impede o herói de cair abaixo do chão
        if self.rect.bottom > HEIGHT:
            self.y = HEIGHT - (self.height // 2)
            self.rect.bottom = HEIGHT
            self.vy = 0
            self.on_ground = True

        # Troca de animação dependendo se está parado ou correndo
        if self.vx != 0:
            self.image_list = hero_run_images
            self.frame = (self.frame + 0.1) % len(self.image_list)
        else:
            self.image_list = hero_idle_images
            self.frame = (self.frame + 0.05) % len(self.image_list)

        # Atualiza imagem e posição do ator
        self.actor.image = self.image_list[int(self.frame)]
        self.actor.pos = (self.x, self.rect.bottom - self.actor.height // 2)

        # Espelha o personagem se mudar de direção
        if self.vx < 0 and self.facing_right:
            self.actor.angle = 180
            self.facing_right = False
        elif self.vx > 0 and not self.facing_right:
            self.actor.angle = 0
            self.facing_right = True

    def take_damage(self):
        if not self.invincible:
            self.health -= 1
            self.invincible = True
            self.invincible_time = 60  # invencibilidade por 60 frames (~1 segundo)
            if music_on and sounds.hit:
                sounds.hit.play()
            if self.health <= 0:
                game_over()

    def draw(self):
        # Pisca quando invencível
        if not self.invincible or (self.invincible and self.invincible_time % 10 < 5):
            self.actor.draw()
        
        # Desenha o indicador de vida (corações vermelhos)
        for i in range(self.max_health):
            if i < self.health:
                screen.draw.filled_rect(Rect(self.x - 32 + i * 12, self.y - 50, 10, 10), "red")
            else:
                screen.draw.rect(Rect(self.x - 32 + i * 12, self.y - 50, 10, 10), "red")


# Classe de inimigos (terrestres ou voadores)
class Enemy:
    def __init__(self, pos, patrol_range, enemy_type="ground"):
        self.x, self.y = pos
        self.patrol_start, self.patrol_end = patrol_range
        self.vx = 2
        self.vy = 0
        self.frame = 0
        self.type = enemy_type
        self.image_list = enemy_move_images if enemy_type == "ground" else enemy_flying_images
        self.actor = Actor(self.image_list[0], (self.x, self.y))
        
        if enemy_type == "flying":
            self.actor.scale = 2.0
            self.rect = Rect(self.x - 32, self.y - 64, 64, 128)
        else:
            self.rect = Rect(self.x - 16, self.y - 32, 32, 64)
            
        self.damage = 1
        self.facing_right = True
        self.actor.angle = 0

        if enemy_type == "flying":
            self.patrol_height = 100
            self.original_y = pos[1]
            self.vx = 1.5

    def update(self):
        self.x += self.vx

        # Movimento vertical em forma de seno se for inimigo voador
        if self.type == "flying":
            self.y = self.original_y + math.sin(self.x/50) * self.patrol_height

        # Inverte direção ao atingir extremos do patrulhamento
        if self.x < self.patrol_start or self.x > self.patrol_end:
            self.vx *= -1
            if self.vx > 0 and not self.facing_right:
                self.actor.angle = 0
                self.facing_right = True
            elif self.vx < 0 and self.facing_right:
                self.actor.angle = 180
                self.facing_right = False

        # Atualiza frame de animação
        self.frame = (self.frame + 0.1) % len(self.image_list)
        self.actor.image = self.image_list[int(self.frame)]
        self.actor.pos = (self.x, self.rect.bottom - self.actor.height // 2)

        # Atualiza retângulo de colisão
        if self.type == "flying":
            self.rect = Rect(self.x - 32, self.y - 64, 64, 128)
        else:
            self.rect = Rect(self.x - 16, self.y - 32, 32, 64)

    def draw(self):
        self.actor.draw()


# Plataforma sobre a qual o herói pode andar
class Platform:
    def __init__(self, x, y, width, height):
        self.rect = Rect(x, y, width, height)

    def draw(self):
        screen.draw.filled_rect(self.rect, (100, 100, 255))


# Portal que representa o fim da fase
class Portal:
    def __init__(self, pos):
        self.x, self.y = pos
        self.actor = Actor(portal_images[0], (self.x, self.y))
        self.rect = Rect(self.x - 32, self.y - 64, 64, 128)
        self.frame = 0
        self.animation_speed = 0.15
        
    def update(self):
        self.frame = (self.frame + self.animation_speed) % len(portal_images)
        self.actor.image = portal_images[int(self.frame)]
        self.actor.pos = (self.x, self.y)

    def draw(self):
        self.actor.draw()


# Botões usados nos menus
class Button:
    def __init__(self, text, pos, action):
        self.text = text
        self.pos = pos
        self.rect = Rect(pos[0], pos[1], 200, 50)
        self.action = action

    def draw(self):
        screen.draw.filled_rect(self.rect, (50, 50, 150))
        screen.draw.textbox(self.text, self.rect, color="white", align="center")

    def check_click(self, mouse_pos):
        if self.rect.collidepoint(mouse_pos):
            self.action()


# Inicia o jogo (chamado ao clicar em "Start Game")
def start_game():
    global game_state, hero, enemies, platforms, portal
    game_state = "playing"
    hero = Hero((100, HEIGHT - 64))

    # Criação das plataformas
    platforms = [
        Platform(0, HEIGHT - 40, WIDTH, 40),
        Platform(150, 450, 200, 20),
        Platform(400, 300, 150, 20),
        Platform(600, 200, 100, 20),
        Platform(700, 400, 100, 20),
        Platform(500, 150, 100, 20),
    ]

    # Criação dos inimigos
    enemies = [
        Enemy((300, HEIGHT - 64), (250, 500)),
        Enemy((600, HEIGHT - 64), (550, 750)),
        Enemy((400, 250), (350, 550), "flying"),
        Enemy((700, 350), (650, 800), "flying"),
    ]

    portal = Portal((550, 100))

    if music_on:
        music.play("bg_music")


# Encerrar jogo (quando perde)
def game_over():
    global game_state
    game_state = "game_over"
    setup_menu()


# Verifica se o herói alcançou o portal (vitória)
def check_victory():
    global game_state
    if hero.rect.colliderect(portal.rect):
        hero.score += 1000
        game_state = "victory"
        setup_menu()


# Ativa/desativa música de fundo
def toggle_music():
    global music_on
    music_on = not music_on
    if not music_on:
        music.stop()
    else:
        if game_state == "playing":
            music.play("bg_music")


# Encerra o jogo
def quit_game():
    exit()


# Configura os botões do menu (menu inicial, vitória ou game over)
def setup_menu():
    global buttons
    buttons.clear()
    if game_state == "game_over":
        buttons.append(Button("Game Over - Try Again", (WIDTH // 2 - 100, 200), start_game))
    elif game_state == "victory":
        buttons.append(Button("You Won!", (WIDTH // 2 - 100, 150), start_game))
        buttons.append(Button("Play Again", (WIDTH // 2 - 100, 220), start_game))
    else:
        buttons.append(Button("Start Game", (WIDTH // 2 - 100, 200), start_game))
    buttons.append(Button("Toggle Music", (WIDTH // 2 - 100, 270), toggle_music))
    buttons.append(Button("Quit", (WIDTH // 2 - 100, 340), quit_game))


setup_menu()  # configura menu inicial

# Atualização contínua do jogo (executado a cada frame)
def update():
    if game_state == "playing":
        hero.update()
        for enemy in enemies:
            enemy.update()
            if hero.rect.colliderect(enemy.rect) and not hero.invincible:
                hero.take_damage()
        portal.update()
        check_victory()

# Desenho dos elementos na tela (executado a cada frame)
def draw():
    screen.clear()
    if game_state == "menu":
        screen.draw.text("Sky Jumper", center=(WIDTH // 2, 100), fontsize=60, color="white")
        for button in buttons:
            button.draw()
    elif game_state == "game_over":
        screen.draw.text("Game Over", center=(WIDTH // 2, 100), fontsize=60, color="red")
        for button in buttons:
            button.draw()
    elif game_state == "victory":
        screen.draw.text("Victory!", center=(WIDTH // 2, 100), fontsize=60, color="green")
        for button in buttons:
            button.draw()
    elif game_state == "playing":
        screen.fill((135, 206, 235))  # cor de fundo azul céu
        for platform in platforms:
            platform.draw()
        hero.draw()
        for enemy in enemies:
            enemy.draw()
        portal.draw()

# Detecta clique do mouse e ativa botões do menu
def on_mouse_down(pos):
    if game_state in ["menu", "game_over", "victory"]:
        for button in buttons:
            button.check_click(pos)

# Inicia o jogo com Pygame Zero
import pgzrun
pgzrun.go()
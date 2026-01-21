import pygame
import random
import math
import matplotlib.pyplot as plt

# --- SIMULATION PARAMETERS (Fixed and Interactive) ---
WIDTH, HEIGHT = 800, 600
FPS = 60
TIMESTEP = 0
POPULATION_SIZE = 300

# Epidemic Constants
INFECTION_RADIUS = 8
INCUBATION_TIME = 600
QUARANTINE_ZONE = pygame.Rect(50, HEIGHT - 150, 200, 100)

# Colors
BACKGROUND_COLOR = (25, 25, 40)
SUSCEPTIBLE_COLOR = (0, 128, 255)
INFECTED_COLOR = (255, 0, 0)
RECOVERED_COLOR = (0, 255, 0)
IMMUNE_COLOR = (255, 255, 0)
QUARANTINE_COLOR = (50, 50, 50)
TEXT_COLOR = (200, 200, 200)

# Interactive Parameters (User-Controlled)
INFECTION_PROBABILITY = 0.0005
RECOVERY_RATE = 0.95
VACCINATION_RATE = 0.0

# --- GLOBAL LISTS AND HISTORY DICTIONARY ---
agents = []
total_infections_cumulative = 0
total_recoveries_cumulative = 0

history = {
    'time': [],
    'S': [],
    'I': [],
    'R': [],
    'D': [],
    'Immune': [],
    'infections_per_sec': [],
    'recoveries_per_sec': [],
}

# --- PYGAME SETUP ---
pygame.init()
FONT = pygame.font.SysFont(None, 24)
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Project 2: SIR Epidemic Simulation")
clock = pygame.time.Clock()


# --- AGENT CLASS ---

class Agent:
    def __init__(self, state="S", position=None):
        self.state = state
        self.position = position or pygame.math.Vector2(random.uniform(0, WIDTH), random.uniform(0, HEIGHT))
        self.velocity = pygame.math.Vector2(random.uniform(-1, 1), random.uniform(-1, 1)).normalize()
        self.speed = 1.5
        self.time_infected = 0
        self.color = self._get_color()
        self.infection_score = 0

    def _get_color(self):
        if self.state == 'S': return SUSCEPTIBLE_COLOR
        if self.state == 'I': return INFECTED_COLOR
        if self.state == 'R': return RECOVERED_COLOR
        if self.state == 'Immune': return IMMUNE_COLOR
        return TEXT_COLOR

    def update(self):
        global total_recoveries_cumulative

        # 1. State-Dependent Movement
        if self.state == 'I' and QUARANTINE_ZONE.collidepoint(self.position.x, self.position.y):
            self.velocity *= 0.8
        elif random.random() < 0.01:
            angle = random.uniform(-math.pi / 8, math.pi / 8)
            self.velocity = self.velocity.rotate(math.degrees(angle)).normalize()

        # 2. Update Position
        self.position += self.velocity * self.speed
        self._bounce_off_walls()

        # 3. Handle Infected State Transitions
        if self.state == 'I':
            self.time_infected += 1

            if self.time_infected >= INCUBATION_TIME:
                if random.random() < RECOVERY_RATE:
                    self.state = 'R'
                    self.color = self._get_color()
                    total_recoveries_cumulative += 1
                else:
                    return "DEAD"

        return "ALIVE"

    def _bounce_off_walls(self):
        if self.position.x <= 0 or self.position.x >= WIDTH:
            self.velocity.x *= -1
        if self.position.y <= 0 or self.position.y >= HEIGHT:
            self.velocity.y *= -1
        self.position.x = max(0, min(self.position.x, WIDTH))
        self.position.y = max(0, min(self.position.y, HEIGHT))

    def draw(self):
        pygame.draw.circle(screen, self.color, (int(self.position.x), int(self.position.y)), 3)


# --- CORE EPIDEMIOLOGICAL LOGIC ---

def spread_disease(all_agents):
    global total_infections_cumulative

    infected_agents = [a for a in all_agents if a.state == 'I']
    susceptible_agents = [a for a in all_agents if a.state == 'S']

    # 1. Update Infection Scores
    for s_agent in susceptible_agents:
        for i_agent in infected_agents:
            distance = s_agent.position.distance_to(i_agent.position)

            if distance < INFECTION_RADIUS:
                s_agent.infection_score += 1

    # 2. Infection/State Transition
    for s_agent in susceptible_agents:
        if s_agent.infection_score > 0:
            infection_chance = INFECTION_PROBABILITY * s_agent.infection_score

            if random.random() < infection_chance:
                s_agent.state = 'I'
                s_agent.color = s_agent._get_color()
                s_agent.infection_score = 0
                total_infections_cumulative += 1


def initialize_population():
    global agents, TIMESTEP, total_infections_cumulative, total_recoveries_cumulative

    agents.clear()

    num_infected_start = max(1, int(POPULATION_SIZE * 0.01))
    num_vaccinated = int(POPULATION_SIZE * VACCINATION_RATE)

    # 1. Create Immune (Vaccinated) Agents
    for _ in range(num_vaccinated):
        agents.append(Agent(state='Immune'))

    # 2. Create Infected Agents
    for _ in range(num_infected_start):
        agents.append(Agent(state='I'))

    # 3. Create Susceptible Agents
    num_susceptible = POPULATION_SIZE - num_infected_start - num_vaccinated
    for _ in range(num_susceptible):
        agents.append(Agent(state='S'))

    TIMESTEP = 0
    total_infections_cumulative = num_infected_start
    total_recoveries_cumulative = 0


def reset_simulation():
    global history
    initialize_population()
    history = {
        'time': [], 'S': [], 'I': [], 'R': [], 'D': [], 'Immune': [],
        'infections_per_sec': [], 'recoveries_per_sec': [],
    }


# --- VISUALIZATION AND DATA FUNCTIONS ---

def draw_quarantine_zone():
    pygame.draw.rect(screen, QUARANTINE_COLOR, QUARANTINE_ZONE)
    text = FONT.render("Quarantine Zone", True, TEXT_COLOR)
    screen.blit(text, (QUARANTINE_ZONE.x + 5, QUARANTINE_ZONE.y + 5))


def draw_legend():
    text_y = 10

    states = [
        ("Susceptible (Blue)", SUSCEPTIBLE_COLOR),
        ("Infected (Red)", INFECTED_COLOR),
        ("Recovered (Green)", RECOVERED_COLOR),
        ("Immune/Vaccinated (Yellow)", IMMUNE_COLOR)
    ]
    controls = [
        (f"Infection Rate ({INFECTION_PROBABILITY:.4f}) - Up/Down", TEXT_COLOR),
        (f"Recovery Rate ({RECOVERY_RATE:.2f}) - Plus/Minus", TEXT_COLOR),
        (f"Vaccination % ({VACCINATION_RATE * 100:.0f}%) - V key", TEXT_COLOR),
        ("Press G for Graphs, R to Reset", TEXT_COLOR)
    ]

    for label, color in states:
        screen.blit(FONT.render(label, True, color), (10, text_y))
        text_y += 20

    text_y += 10
    for label, color in controls:
        screen.blit(FONT.render(label, True, color), (10, text_y))
        text_y += 20


def update_history():
    global total_infections_cumulative, total_recoveries_cumulative

    if TIMESTEP % 60 == 0:
        current_time = TIMESTEP / 60

        counts = {'S': 0, 'I': 0, 'R': 0, 'Immune': 0}
        for agent in agents:
            if agent.state in counts:
                counts[agent.state] += 1

        dead_count = POPULATION_SIZE - (counts['S'] + counts['I'] + counts['R'] + counts['Immune'])

        if history['time']:
            prev_total_infections = history['I'][-1] + history['R'][-1] + history['D'][-1]
            prev_total_recoveries = history['R'][-1]
        else:
            prev_total_infections = 0
            prev_total_recoveries = 0

        # Calculate Infection Rate
        current_total_infections = counts['I'] + counts['R'] + dead_count
        infections_per_sec = current_total_infections - prev_total_infections

        # Calculate Recovery Rate
        current_total_recoveries = counts['R']
        recoveries_per_sec = current_total_recoveries - prev_total_recoveries

        # Log data
        history['time'].append(current_time)
        history['S'].append(counts['S'])
        history['Immune'].append(counts['Immune'])
        history['I'].append(counts['I'])
        history['R'].append(counts['R'])
        history['D'].append(dead_count)
        history['infections_per_sec'].append(infections_per_sec)
        history['recoveries_per_sec'].append(recoveries_per_sec)


def show_graphs():
    if not history['time'] or len(history['time']) < 2:
        print("Not enough data collected yet (need at least 2 seconds).")
        return

    fig, axes = plt.subplots(3, 1, figsize=(10, 10))
    fig.suptitle(f'SIR Model Simulation (Population: {POPULATION_SIZE})', fontsize=16)

    # 1. Population Dynamics
    axes[0].plot(history['time'], history['S'], label='Susceptible', color='blue')
    axes[0].plot(history['time'], history['Immune'], label='Immune (Vaccinated)', color='yellow')
    axes[0].plot(history['time'], history['I'], label='Infected', color='red')
    axes[0].plot(history['time'], history['R'], label='Recovered', color='green')
    axes[0].plot(history['time'], history['D'], label='Dead', color='black')
    axes[0].set_ylabel('Population Count')
    axes[0].set_title('Population States Over Time')
    axes[0].legend()
    axes[0].grid(True)

    # 2. Infection Rate (New Infections per Second)
    axes[1].plot(history['time'], history['infections_per_sec'], label='Infection Rate', color='orange')
    axes[1].set_ylabel('Count / Second')
    axes[1].set_title('Infection Rate')
    axes[1].grid(True)

    # 3. Recovery Rate (Recoveries per Second)
    axes[2].plot(history['time'], history['recoveries_per_sec'], label='Recovery Rate', color='purple')
    axes[2].set_xlabel('Time (seconds)')
    axes[2].set_ylabel('Count / Second')
    axes[2].set_title('Recovery Rate')
    axes[2].grid(True)

    plt.tight_layout()
    plt.show()


# --- MAIN LOOP EXECUTION ---

initialize_population()
running = True

try:
    while running:
        # Check for game end conditions:
        if not agents or not [a for a in agents if a.state == 'I']:
            running = False
            break

        clock.tick(FPS)
        screen.fill(BACKGROUND_COLOR)

        TIMESTEP += 1

        # 1. Event Handling (Controls)
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_g:
                    show_graphs()
                elif event.key == pygame.K_r:
                    reset_simulation()

                # Adjust Infection Probability
                elif event.key == pygame.K_UP:
                    INFECTION_PROBABILITY = min(0.005, INFECTION_PROBABILITY + 0.0001)
                elif event.key == pygame.K_DOWN:
                    INFECTION_PROBABILITY = max(0.0001, INFECTION_PROBABILITY - 0.0001)

                # Adjust Recovery Rate
                elif event.key == pygame.K_PLUS or event.key == pygame.K_EQUALS:
                    RECOVERY_RATE = min(1.0, RECOVERY_RATE + 0.05)
                elif event.key == pygame.K_MINUS:
                    RECOVERY_RATE = max(0.0, RECOVERY_RATE - 0.05)

                # Apply Vaccination
                elif event.key == pygame.K_v:

                    VACCINATION_RATE = min(0.1, VACCINATION_RATE + 0.1)
                    vaccinate_candidates = [a for a in agents if a.state == 'S']
                    if vaccinate_candidates:
                        num_to_vaccinate = int(POPULATION_SIZE * 0.1)
                        for agent in random.sample(vaccinate_candidates,
                                                   k=min(len(vaccinate_candidates), num_to_vaccinate)):
                            if random.random() < 0.9:
                                agent.state = 'Immune'
                                agent.color = agent._get_color()

        # 2. Spread Disease
        spread_disease(agents)

        # 3. Update Agents
        new_agents_list = []
        for agent in agents:
            status = agent.update()
            if status != "DEAD":
                new_agents_list.append(agent)

        agents = new_agents_list

        # 4. History Tracking and Rendering
        update_history()
        draw_quarantine_zone()
        for agent in agents:
            agent.draw()

        draw_legend()

        pygame.display.flip()

finally:
    pygame.quit()
    if len(history['time']) > 1:
        print("Simulation ended. Displaying graphs...")
        show_graphs()
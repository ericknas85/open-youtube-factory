"""
Temporada 1 v2.0 — 20 Episódios Atualizados com Pesquisa Viral Real (yt-dlp, 289 vídeos / 76 outliers)
Gera:
  - editorial/20_episodios_prontos.json (pronto para run_pipeline.py --editorial-id N)
  - editorial/PLANO_20_EPISODIOS.md (calendário de 2 meses: 20 longos + 40 Shorts + QA completo)
  - Carrega os 20 temas com prioridade máxima no SQLite (data/canal_dark.db)
"""

import hashlib
import json
from pathlib import Path
from typing import List

from src.config import BASE_DIR
from src.db import init_db, save_topic
from src.qa_tools import lint_title_thumb, score_hook


EPISODES: List[dict] = [
    {
        "id": 1,
        "pillar": "James Webb (Outlier 3.83x EN / 3.80x PT)",
        "viral_proof": "Anton Petrov 3.83x (930K) + Space Today 3.80x (228K) — Little Red Dots",
        "sources": ["NASA JWST Archive", "ESA/Webb", "Space.com (2025/2026)"],
        "visual_seed": "james webb deep space red galaxies black hole",
        "pt": {
            "title": "As Estrelas Buraco Negro Que o James Webb Descobriu",
            "thumb": "NÃO SÃO GALÁXIAS",
            "hook": "400 milhões de anos após o Big Bang, o James Webb encontrou pontos vermelhos que não são galáxias — o que está escondido dentro deles?",
            "chapters": ["Os Pontos Vermelhos Impossíveis", "Por Que Não São Galáxias", "O Problema da Massa", "Dentro do Casulo de Gás", "Estrelas Buraco Negro", "O Que Muda na Cosmologia"],
            "angles": ["Analogia de energia: bilhões de sóis compactados no tamanho do Sistema Solar", "Comparação direta entre galáxia comum e Little Red Dots (CW-LRD-z10)", "Por que buracos negros podem ter nascido ANTES das galáxias"],
            "shorts": ["O objeto de 400 milhões de anos que quebrou o Big Bang", "Como uma estrela pode esconder um buraco negro por dentro"],
        },
        "en": {
            "title": "The Black Hole Stars James Webb Just Uncovered",
            "thumb": "NOT GALAXIES",
            "hook": "400 million years after the Big Bang, James Webb spotted glowing red dots that are not galaxies — yet what monster is hiding inside them?",
            "chapters": ["The Impossible Red Dots", "Why They Aren't Galaxies", "The Mass Paradox", "Inside the Gas Cocoon", "Black Hole Stars Explained", "Rewriting Cosmic Dawn"],
            "angles": ["Scale analogy: billions of suns crammed into a solar-system volume", "Direct comparison between normal galaxies and CW-LRD-z10", "Why supermassive black holes may have formed before galaxies"],
            "shorts": ["The 400-million-year-old object that broke cosmology", "How a star cocoon can hide a monster black hole"],
        },
    },
    {
        "id": 2,
        "pillar": "Sistema Solar Extremo (Outlier 4.09x EN)",
        "viral_proof": "Astrum 4.09x (4.5M views) — Uranus: The Weirdest Planet in the Solar System",
        "sources": ["NASA Voyager 2 Archive", "ESA Uranus Orbiter Study", "Nature Astronomy"],
        "visual_seed": "uranus ice giant tilted rings deep space",
        "pt": {
            "title": "Urano: O Planeta Mais Bizarro do Sistema Solar",
            "thumb": "TOMBADO DE LADO",
            "hook": "Em 1986, a Voyager 2 da NASA encontrou Urano tombado a 98 graus com invernos de 42 anos — mas o que atingiu esse gigante?",
            "chapters": ["O Gigante Esquecido", "O Impacto Que Deitou Um Planeta", "42 Anos de Noite Eterna", "Um Campo Magnético Totalmente Torto", "Chuva de Diamantes no Interior", "A Nova Missão da NASA"],
            "angles": ["Por que Urano irradia quase zero calor interno comparado a Netuno", "Visualização 3D da órbita rolando como uma bola de boliche ao redor do Sol", "Os oceanos ocultos nas luas Miranda e Ariel"],
            "shorts": ["Urano rola de lado e tem invernos que duram 42 anos seguidos", "Por que a NASA nunca mais voltou a Urano desde 1986"],
        },
        "en": {
            "title": "Uranus: The Weirdest Planet in Our Solar System",
            "thumb": "TILTED 98 DEGREES",
            "hook": "In 1986, NASA's Voyager 2 found Uranus knocked 98 degrees sideways with 42-year winters — yet what hidden catastrophe tipped an entire planet?",
            "chapters": ["The Forgotten Ice Giant", "The Impact That Tipped a World", "42 Years of Eternal Night", "A Broken Magnetic Field", "Diamond Rain Inside", "NASA's Return Mission"],
            "angles": ["Why Uranus radiates almost zero internal heat compared to Neptune", "3D orbital visualization of a planet rolling sideways around the Sun", "Hidden subsurface oceans inside Miranda and Ariel"],
            "shorts": ["Uranus rolls sideways and has winters lasting 42 years straight", "Why NASA never sent another spacecraft to Uranus after 1986"],
        },
    },
    {
        "id": 3,
        "pillar": "Física Quântica & Realidade (Outlier 9.54x EN)",
        "viral_proof": "Cool Worlds 9.54x (2.9M views) — The Strangest Idea in Science: Quantum Immortality",
        "sources": ["Hugh Everett Many-Worlds (1957)", "Max Tegmark MIT", "Physical Review"],
        "visual_seed": "quantum multiverse branching light spacetime",
        "pt": {
            "title": "Imortalidade Quântica: A Ideia Mais Bizarra da Física",
            "thumb": "VOCÊ NUNCA MORRE?",
            "hook": "Em 1957, físicos da Universidade de Princeton propuseram que o universo se divide a cada segundo — mas isso prova que você nunca morre?",
            "chapters": ["O Experimento Que Assustou Físicos", "A Interpretação de Muitos Mundos", "O Que É Imortalidade Quântica", "O Paradoxo do Observador", "Onde a Teoria Quebra na Prática", "O Que a Física Realmente Diz"],
            "angles": ["Explicação visual clara de superposição e ramificação quântica sem misticismo", "Diferença entre sobrevivência matemática e envelhecimento biológico real", "Por que físicos famosos como Sean Carroll e Max Tegmark debatem isso"],
            "shorts": ["A teoria quântica mais perturbadora já proposta por físicos", "Se existem infinitos universos, você sobrevive em todos?"],
        },
        "en": {
            "title": "Quantum Immortality: The Strangest Idea in Physics",
            "thumb": "CAN YOU NEVER DIE?",
            "hook": "In 1957, quantum physics suggested reality splits every instant — yet does Many-Worlds actually mean your consciousness can never die?",
            "chapters": ["The Thought Experiment That Shook Physics", "Many-Worlds Explained Simply", "What Is Quantum Immortality?", "The Observer Paradox", "Where the Theory Breaks Down", "What Modern Physics Really Says"],
            "angles": ["Clean visual explanation of quantum branching without pseudoscience", "Why biological aging defeats simple binary quantum survival", "How physicists like Max Tegmark and Sean Carroll debate the math"],
            "shorts": ["The strangest thought experiment ever proposed in quantum physics", "If infinite universes exist, can you ever experience dying?"],
        },
    },
    {
        "id": 4,
        "pillar": "Exploração Espacial (Outlier 3.00x EN)",
        "viral_proof": "Astrum 3.00x (3.3M views) — What Voyager 1 Found Beyond the Edge of Our Solar System",
        "sources": ["NASA JPL Voyager Mission", "Deep Space Network", "Nature Astronomy"],
        "visual_seed": "voyager spacecraft interstellar deep space",
        "pt": {
            "title": "O Que a Voyager 1 Encontrou Além da Borda do Sistema Solar",
            "thumb": "24 BILHÕES DE KM",
            "hook": "A 24 bilhões de km, a Voyager 1 da NASA cruzou uma parede de 30.000 graus — mas por que não derreteu?",
            "chapters": ["A Partida de 1977", "A Parede de Plasma na Heliopausa", "O Zumbido Constante do Espaço Interestelar", "A Pane Quase Fatal de 2024", "O Milagre da NASA a 22 Horas-Luz", "O Último Sinal Antes do Silêncio"],
            "angles": ["Por que 30.000 graus na heliopausa não derreteram a sonda de 1977", "Como 69 KB de memória ainda conversam com antenas na Terra", "O que a Voyager 1 vai cruzar daqui a 40.000 anos"],
            "shorts": ["A Voyager 1 atravessou uma parede de 30 mil graus sem derreter", "A NASA consertou um chip de 1977 a 24 bilhões de km da Terra"],
        },
        "en": {
            "title": "What Voyager 1 Found Beyond the Edge of Our Solar System",
            "thumb": "15 BILLION MILES",
            "hook": "15 billion miles from Earth, NASA's 1977 Voyager 1 crossed a 50,000-degree wall of fire — yet why didn't it melt outside our Solar System?",
            "chapters": ["The 1977 Grand Tour", "The Wall of Fire at the Heliopause", "The Eerie Hum of Interstellar Space", "The Near-Fatal Computer Glitch", "45-Hour Round-Trip Repair", "The Final Signal"],
            "angles": ["Why a 50,000-degree plasma wall didn't melt a 1977 spacecraft", "69 KB of vintage memory still talking across 22 light-hours", "What Voyager 1 will encounter 40,000 years from now"],
            "shorts": ["Voyager 1 passed through a 50,000-degree wall of fire intact", "NASA fixed a 1977 computer 15 billion miles from Earth"],
        },
    },
    {
        "id": 5,
        "pillar": "Defesa Planetária (Outlier 2.68x PT / 2.16x EN)",
        "viral_proof": "Space Today 2.68x (161K) + Anton Petrov 2.16x (525K) — ESA Hera at Dimorphos",
        "sources": ["ESA Hera Mission", "NASA DART JPL", "Nature Communications"],
        "visual_seed": "asteroid impact spacecraft deep space rocks",
        "pt": {
            "title": "A Missão Hera Chegou ao Asteroide Que a NASA Desviou",
            "thumb": "ESTRAGO REVELADO",
            "hook": "Em 2022, a NASA colidiu uma nave a 22.000 km/h no asteroide Dimorphos — mas por que a sonda Hera encontrou algo impossível ali?",
            "chapters": ["O Teste de Defesa da Terra", "O Impacto de 22.000 km/h", "A Surpresa: O Asteroide Mudou de Forma", "O Que a Missão Hera Encontrou de Perto", "E Se Um Asteroide Real Vier Hoje?", "O Novo Escudo Planetário"],
            "angles": ["Por que Dimorphos não ganhou uma cratera, mas se deformou inteiro como pilha de entulho", "Como 33 minutos de mudança na órbita salvam um planeta inteiro", "O que aprendemos para um asteroide assassino real"],
            "shorts": ["A NASA bateu num asteroide e mudou o formato inteiro dele", "A sonda europeia finalmente mostrou o estrago da missão DART"],
        },
        "en": {
            "title": "Hera Reached NASA's Crashed Asteroid and Found a Surprise",
            "thumb": "DAMAGE REVEALED",
            "hook": "In 2022, NASA slammed a spacecraft into asteroid Dimorphos at 14,000 mph — yet why did ESA's Hera mission find something unexpected?",
            "chapters": ["Humanity's First Planetary Defense Test", "The 14,000 MPH Impact", "No Crater: The Whole Asteroid Reshaped", "What ESA's Hera Found Up Close", "Could We Stop a Real Killer Asteroid?", "Earth's Future Defense Grid"],
            "angles": ["Why rubble-pile asteroids deform completely instead of forming simple craters", "How a 33-minute orbital shift saves an entire planet years ahead", "What Hera's close-up radar changes for Earth defense"],
            "shorts": ["NASA hit an asteroid and reshaped the entire rock instead of a crater", "ESA's Hera spacecraft just revealed the aftermath of NASA's crash"],
        },
    },
    {
        "id": 6,
        "pillar": "Paradoxo de Fermi (Outlier 4.61x / 4.93x EN)",
        "viral_proof": "Cool Worlds 4.61x (1.4M) & 4.93x (1.5M) — First Contact Will Be Their Last Words / Grabby Aliens",
        "sources": ["SETI Institute", "David Kipping / Columbia", "Oxford FHI"],
        "visual_seed": "milky way galaxy alien signal deep space",
        "pt": {
            "title": "Nosso Primeiro Contato Alienígena Será a Última Mensagem Deles",
            "thumb": "ÚLTIMO SUSPIRO",
            "hook": "Existem 200 bilhões de estrelas na Via Láctea, mas a matemática de 2025 mostra algo assustador — por que só ouviremos civilizações morrendo?",
            "chapters": ["O Silêncio de 200 Bilhões de Estrelas", "A Teoria dos Alienígenas Expansivos", "Por Que Civilizações Estáveis São Invisíveis", "O Último Grito no Universo", "O Grande Filtro Está à Frente?", "O Que Faremos Se Um Sinal Chegar"],
            "angles": ["A hipótese escatológica de David Kipping: supernovas e colapsos brilham mais que paz", "Comparação entre Grabby Aliens, Floresta Sombria e Grande Filtro", "Por que o silêncio do SETI não prova que estamos sozinhos"],
            "shorts": ["Por que o primeiro sinal alienígena pode ser um pedido de socorro", "A matemática assustadora por trás do silêncio da Via Láctea"],
        },
        "en": {
            "title": "Our First Contact With Aliens Will Be Their Last Words",
            "thumb": "FINAL MESSAGE",
            "hook": "200 billion stars fill the Milky Way, yet 2025 astrophysics predicts something chilling — why might we only hear dying civilizations?",
            "chapters": ["The Silence of 200 Billion Stars", "The Grabby Aliens Model", "Why Quiet Civilizations Stay Invisible", "The Loudest Signal Is a Collapse", "Is the Great Filter Ahead of Us?", "What Happens If We Hear Them"],
            "angles": ["David Kipping's Eschatian Hypothesis: dying civilizations shine brightest", "Comparing Grabby Aliens, Dark Forest, and the Great Filter", "Why 60 years of SETI silence does not prove we are alone"],
            "shorts": ["Why our first alien signal could be a civilization's final cry", "The chilling math behind why the Milky Way is completely silent"],
        },
    },
    {
        "id": 7,
        "pillar": "Buracos Negros & Escala (Outlier 3.30x EN)",
        "viral_proof": "Epic Spaceman 3.30x (3.3M views) — 4 Million Suns in a Black Hole Over New York",
        "sources": ["NASA Goddard Simulation", "Event Horizon Telescope", "Einstein General Relativity"],
        "visual_seed": "black hole event horizon accretion disk gravity",
        "pt": {
            "title": "4 Milhões de Sóis: O Que Acontece Ao Cair Num Buraco Negro",
            "thumb": "PONTO SEM RETORNO",
            "hook": "Se colocarmos 4 milhões de sóis num buraco negro como Sagitário A, você cruza a borda sem sentir nada — mas por que nunca volta?",
            "chapters": ["4 Milhões de Sóis em Escala Real", "A Aproximação e a Esfera de Fótons", "Cruzando o Horizonte de Eventos", "Quando o Tempo Congela do Lado de Fora", "Espaguetificação: Pequeno vs Gigante", "O Mistério da Singularidade"],
            "angles": ["Escala visual chocante: Sagitário A* comparado ao Sistema Solar e à Terra", "Por que cair em um buraco negro GIGANTE é mais suave na entrada do que em um pequeno", "Como espaço e tempo trocam de papel dentro do horizonte"],
            "shorts": ["Você sobreviveria ao entrar em um buraco negro de 4 milhões de sóis?", "Por que o tempo congela na borda de um buraco negro"],
        },
        "en": {
            "title": "4 Million Suns: What Happens Second by Second in a Black Hole",
            "thumb": "NO WAY BACK",
            "hook": "Pack 4 million suns into Sagittarius A and crossing its edge feels completely calm — yet why can nobody ever escape Einstein's horizon?",
            "chapters": ["4 Million Suns at True Scale", "Approaching the Photon Sphere", "Crossing the Event Horizon", "Frozen in Time From Outside", "Spaghettification: Small vs Giant", "Inside the Singularity"],
            "angles": ["Jaw-dropping visual scale: Sagittarius A* next to our Solar System", "Why a GIANT black hole lets you cross intact while a small one rips you early", "How space and time literally swap roles inside the horizon"],
            "shorts": ["Could you survive crossing a 4-million-sun black hole's edge?", "Why time freezes completely at the edge of a black hole"],
        },
    },
    {
        "id": 8,
        "pillar": "Escala Extrema & Microuniverso (Outlier 12.33x PT / 4.70x EN)",
        "viral_proof": "Space Today 12.33x (740K) Zeptoverso + Epic Spaceman 4.70x (4.7M) Shrink 10x",
        "sources": ["CERN LHC", "NIST Quantum Physics", "Planck Scale Astrophysics"],
        "visual_seed": "quantum atoms particles subatomic glowing universe",
        "pt": {
            "title": "Do Universo ao Zeptoverso: Encolhendo Até o Limite do Espaço",
            "thumb": "10⁻²¹ METROS",
            "hook": "Se você encolher 10 vezes a cada segundo, passa dos átomos ao Zeptoverso do CERN — mas o que existe no menor pixel do universo?",
            "chapters": ["A Viagem Para Dentro da Matéria", "O Vazio Absurdo Dentro do Átomo", "Quarks, Glúons e Energia Pura", "Batendo na Porta do Zeptoverso", "A Escala de Planck: O Pixel da Realidade", "O Que Muda Se o Espaço For Granulado"],
            "angles": ["Comparação visual contínua: de humano a célula, átomo, próton, zeptometro e Planck", "Por que 99,9999999% do seu corpo é literalmente espaço vazio", "Como o LHC enxerga distâncias menores que um bilionésimo de átomo"],
            "shorts": ["O que acontece se você encolher até o menor pixel do universo", "99,9999999% do seu corpo é espaço vazio — veja o que sobra"],
        },
        "en": {
            "title": "Shrinking to the Zeptoverse: The Smallest Scale of Reality",
            "thumb": "10⁻²¹ METERS",
            "hook": "Shrink 10 times every second and you plunge past atoms into CERN's Zeptoverse — yet what hides at the smallest pixel of reality?",
            "chapters": ["The Journey Inside Matter", "The Shocking Emptiness of Atoms", "Quarks, Gluons, and Pure Energy", "Knocking on the Zeptoverse", "The Planck Length: Reality's Pixel", "Is Space Itself Made of Pixels?"],
            "angles": ["Continuous scale dive from human to cell, atom, proton, zeptometer, and Planck", "Why 99.9999999% of your body is pure empty space", "How CERN probes distances smaller than a billionth of an atom"],
            "shorts": ["What happens if you shrink down to the smallest pixel in physics", "99.9999999% of your body is empty space — here is what remains"],
        },
    },
    {
        "id": 9,
        "pillar": "Megastruturas & Futuro (Outlier 3.62x EN / 2.55x PT)",
        "viral_proof": "Cool Worlds 3.62x (1.1M) Dyson Spheres + Space Today 2.55x (153K) Tecnologia Alienígena",
        "sources": ["Project Hephaistos (2024/2025)", "Freeman Dyson (1960)", "ESA Gaia"],
        "visual_seed": "dyson sphere megastructure star futuristic space",
        "pt": {
            "title": "Esferas de Dyson: As 7 Estrelas Que Intrigam a Ciência",
            "thumb": "MEGAESTRUTURA",
            "hook": "Em 2024, astrônomos varreram 5 milhões de estrelas e acharam 7 candidatas a Esferas de Dyson — mas essa megastrutura sobrevive à física?",
            "chapters": ["A Escala de Kardashev", "Por Que Uma Casca Sólida Desabaria", "O Enxame de Dyson Real", "As 7 Estrelas do Projeto Hephaistos", "Como Desmontar Mercúrio Para Construir Uma", "Estamos Vendo Tecnologia Alienígena?"],
            "angles": ["Por que uma esfera sólida quebra sob gravidade, mas um enxame de satélites funciona", "Os 7 objetos reais com excesso de infravermelho encontrados no catálogo Gaia", "Quanto tempo levaria para humanos desmontarem Mercúrio com robôs"],
            "shorts": ["Astrônomos acharam 7 estrelas suspeitas de ter Esferas de Dyson", "Por que uma Esfera de Dyson sólida desabaria em segundos"],
        },
        "en": {
            "title": "Are Dyson Spheres Possible? The 7 Stars Baffling Astronomers",
            "thumb": "MEGASTRUCTURE",
            "hook": "In 2024, astronomers scanned 5 million stars and flagged 7 Dyson Sphere candidates — yet can such a megastructure survive real physics?",
            "chapters": ["The Kardashev Scale Explained", "Why a Solid Shell Collapses", "The Realistic Dyson Swarm", "Project Hephaistos's 7 Mystery Stars", "Disassembling Mercury for Energy", "Are We Seeing Alien Tech?"],
            "angles": ["Engineering truth: solid shells fail, but a solar-sail swarm works", "Real infrared anomalies from Gaia & WISE catalogs in Project Hephaistos", "How self-replicating probes could build a swarm around our Sun"],
            "shorts": ["Astronomers flagged 7 stars as possible Dyson Sphere candidates", "Why a solid Dyson Sphere would tear itself apart in seconds"],
        },
    },
    {
        "id": 10,
        "pillar": "Física de Fronteira (Outlier 3.58x PT)",
        "viral_proof": "Space Today 3.58x (215K) — Dimensão Escondida do Universo",
        "sources": ["CERN Extra Dimensions", "LIGO Gravitational Waves", "Physical Review Letters"],
        "visual_proof_note": "High curiosity gap in both PT-BR & EN-US",
        "visual_seed": "spacetime dimension portal cosmic light geometry",
        "pt": {
            "title": "Encontramos Uma Dimensão Escondida no Universo?",
            "thumb": "ALÉM DO 3D",
            "hook": "A gravidade da Terra é 100 bilhões de vezes mais fraca que um ímã — mas por que o CERN suspeita de outra dimensão?",
            "chapters": ["O Maior Mistério da Gravidade", "Como Funciona Uma 4ª Dimensão Espacial", "Por Que Não Conseguimos Enxergá-la", "O Teste das Ondas Gravitacionais do LIGO", "O Que o CERN Procura em Colisões", "Se Outras Dimensões Forem Reais"],
            "angles": ["Analogia da formiga num cabo de aço para explicar dimensões compactificadas", "Por que um ímã minúsculo vence a gravidade de um planeta inteiro", "Como ondas gravitacionais de estrelas de nêutrons testam dimensões extras"],
            "shorts": ["Por que um ímã de geladeira vence a gravidade da Terra inteira", "Como cientistas procuram dimensões escondidas sem sair da Terra"],
        },
        "en": {
            "title": "Did Physics Just Find a Hidden Dimension in the Universe?",
            "thumb": "BEYOND 3D",
            "hook": "In 2025, CERN and LIGO measured gravity 100 billion times weaker than expected — yet why could it be leaking into a hidden dimension?",
            "chapters": ["Gravity's Biggest Mystery", "What a 4th Spatial Dimension Means", "Why Our Eyes Can't See It", "LIGO's Gravitational Wave Test", "What CERN Hunts Inside Collisions", "If Hidden Dimensions Are Real"],
            "angles": ["Tightrope-and-ant analogy for curled-up extra dimensions", "Why a tiny magnet beats the gravitational pull of an entire planet", "How LIGO neutron-star mergers test gravity leakage"],
            "shorts": ["Why a tiny fridge magnet beats Earth's entire gravity", "How physicists hunt for hidden dimensions using gravitational waves"],
        },
    },
    {
        "id": 11,
        "pillar": "Exploração Lunar (Outlier 2.09x EN — 2.3M views)",
        "viral_proof": "Astrum 2.09x (2.3M views) — The Surprising Danger of Building a Human Colony on the Moon",
        "sources": ["NASA Artemis Program", "ESA Moon Village", "Apollo 11-17 Medical Reports"],
        "visual_seed": "astronaut moon base lunar surface earth horizon",
        "pt": {
            "title": "O Perigo Oculto de Construir Uma Colônia Humana na Lua",
            "thumb": "POEIRA MORTAL",
            "hook": "A NASA quer erguer uma base fixa na Lua até 2030, mas por que a poeira lunar de 4 bilhões de anos corta mais que vidro?",
            "chapters": ["A Volta à Lua com Artemis", "O Inimigo Invisível: Regolito Lunar", "Por Que a Poeira Corta Como Vidro", "Radiação Sem Campo Magnético", "Noites de 14 Dias a -170 Graus", "A Solução: Cavernas Subterrâneas"],
            "angles": ["Sem vento nem água, cada grão de poeira lunar é uma lâmina microscópica afiada", "O relato real dos astronautas da Apollo sobre 'febre do feno lunar'", "Por que tubos de lava subterrâneos são o único abrigo viável"],
            "shorts": ["O maior perigo da Lua não é a falta de ar, mas a poeira dela", "Por que bases na Lua vão precisar ser construídas debaixo do chão"],
        },
        "en": {
            "title": "The Hidden Danger of Building a Human Colony on the Moon",
            "thumb": "DEADLY DUST",
            "hook": "NASA plans a permanent Moon base by 2030, yet why is 4-billion-year-old lunar dust more dangerous to astronauts than vacuum itself?",
            "chapters": ["Returning With NASA Artemis", "The Invisible Enemy: Lunar Regolith", "Why Moon Dust Cuts Like Glass", "Radiation Without a Magnetic Shield", "14-Day Nights at -280°F", "The Solution: Underground Lava Tubes"],
            "angles": ["With zero wind or water, every lunar dust grain is a razor-sharp glass shard", "Real Apollo astronaut reports of toxic 'lunar hay fever'", "Why underground lava tubes are humanity's real lunar shelter"],
            "shorts": ["The deadliest threat on the Moon isn't vacuum — it's the dust", "Why future Moon colonies will have to be built underground"],
        },
    },
    {
        "id": 12,
        "pillar": "Mistérios Reais da Ciência (Outlier 1.93x EN)",
        "viral_proof": "Cool Worlds 1.93x (588K) — Did We Finally Detect Dark Matter Directly?",
        "sources": ["LUX-ZEPLIN / XENONnT", "NASA Fermi Telescope", "arXiv Dark Matter 2026"],
        "visual_seed": "dark matter cosmic web galaxy halo",
        "pt": {
            "title": "A Matéria Escura Foi Detectada? A Química Invisível do Universo",
            "thumb": "85% OCULTA",
            "hook": "85% da matéria do universo nunca foi vista pelo CERN nem pelo Hubble — mas os detectores subterrâneos finalmente captaram algo?",
            "chapters": ["O 85% Que Segura as Galáxias", "O Silêncio dos Detectores Subterrâneos", "O Sinal Misterioso no Centro Galáctico", "E Se Existir Uma Tabela Periódica Escura?", "Estrelas Invisíveis na Via Láctea", "A Próxima Fronteira da Física"],
            "angles": ["Por que a busca por uma única partícula WIMP mudou para modelos de 'setor escuro'", "Como tanques de xenônio a 1,5 km abaixo da terra caçam partículas fantasmas", "O que muda se a matéria escura formar átomos e estrelas próprias"],
            "shorts": ["85% do universo pode ter sua própria tabela periódica invisível", "Cientistas enterraram um tanque a 1,5 km para caçar matéria escura"],
        },
        "en": {
            "title": "Did We Finally Detect Dark Matter? The Invisible Chemistry",
            "thumb": "85% MISSING",
            "hook": "85% of cosmic matter has never been seen by Hubble or CERN — yet did underground detectors finally catch a hidden dark sector?",
            "chapters": ["The 85% Holding Galaxies Together", "Inside Underground Xenon Detectors", "The Mysterious Galactic Center Glow", "Could Dark Matter Have Its Own Chemistry?", "Invisible Dark Stars in Our Galaxy", "The Next Decade of Discovery"],
            "angles": ["Why the single-particle WIMP model is giving way to complex dark sectors", "How mile-deep xenon tanks listen for ghost particles passing through Earth", "What changes if dark matter builds its own invisible atoms"],
            "shorts": ["85% of the universe might have its own hidden periodic table", "Why physicists buried a xenon tank a mile underground"],
        },
    },
    {
        "id": 13,
        "pillar": "Escala & Perspectiva (Outlier 4.30x EN)",
        "viral_proof": "Epic Spaceman 4.30x (4.3M views) — Galaxies in a Pool / Observable Universe Scale",
        "sources": ["NASA Cosmic Horizons", "ESA Planck Mission", "arXiv Cosmology"],
        "visual_seed": "observable universe cosmic web galaxies",
        "pt": {
            "title": "O Que Existe Além da Borda do Universo Observável?",
            "thumb": "93 BILHÕES ANOS-LUZ",
            "hook": "Enxergamos 93 bilhões de anos-luz de ponta a ponta, mas por que a luz além dessa parede da NASA nunca vai chegar à Terra?",
            "chapters": ["A Parede de Luz", "Por Que 93 e Não 13,8 Bilhões", "A Expansão Mais Rápida Que a Luz", "Mais Galáxias ou Vazio Infinito", "A Hipótese do Multiverso", "O Horizonte Que Encolhe"],
            "angles": ["Analogia do navio no oceano para explicar o horizonte cósmico", "Por que o espaço pode expandir mais rápido que a luz sem violar Einstein", "O destino solitário das galáxias daqui a 100 bilhões de anos"],
            "shorts": ["Por que o universo tem 93 bilhões de anos-luz se só tem 13,8 bi de idade", "O limite invisível que nenhum foguete jamais vai cruzar"],
        },
        "en": {
            "title": "What Lies Beyond the Edge of the Observable Universe?",
            "thumb": "93 BILLION LY",
            "hook": "We can see 93 billion light-years across space, yet why will light beyond Hubble's edge never reach Earth?",
            "chapters": ["The Wall of Light", "Why 93 Instead of 13.8 Billion", "Faster Than Light Expansion", "More Galaxies or Infinite Void", "The Multiverse Debate", "A Shrinking Horizon"],
            "angles": ["Ocean horizon ship analogy for cosmic boundaries", "How space expands faster than light without breaking relativity", "Why future civilizations will see an empty black sky"],
            "shorts": ["How a 13.8B-year-old universe is 93B light-years wide", "The invisible cosmic wall no spacecraft can ever cross"],
        },
    },
    {
        "id": 14,
        "pillar": "Luas Oceânicas & Vida (Hype NASA Europa Clipper)",
        "viral_proof": "Evergreen High-CTR + NASA Europa Clipper active mission",
        "sources": ["NASA Europa Clipper", "JPL", "Space.com"],
        "visual_seed": "europa icy moon jupiter ocean space",
        "pt": {
            "title": "O Oceano Secreto Sob o Gelo de Europa e a Missão NASA",
            "thumb": "DOBRO DA TERRA",
            "hook": "Sob 20 quilômetros de gelo em Europa existe um oceano escondido com o dobro de água da Terra — mas como ele nunca congela em Júpiter?",
            "chapters": ["A Lua Rachada de Júpiter", "Por Que a Água Não Congela", "Fontes Hidrotermais no Escuro", "O Que a Sonda Europa Clipper Vai Fazer", "Sinais Químicos de Vida", "Encélado: A Segunda Aposta"],
            "angles": ["Aquecimento de maré explicado pela gravidade brutal de Júpiter", "Paralelo com ecossistemas sem sol nas fossas oceânicas da Terra", "Por que Europa Clipper não vai pousar, mas vai 'cheirar' gêiseres"],
            "shorts": ["Essa lua de Júpiter tem o dobro de água de todos os oceanos da Terra", "Como pode existir vida sem nenhuma luz do Sol em Europa"],
        },
        "en": {
            "title": "The Hidden Ocean Under Europa's Ice and NASA's Hunt",
            "thumb": "2X EARTH'S WATER",
            "hook": "Beneath 20 kilometers of ice on Jupiter's moon Europa lies an ocean hidden with twice Earth's water — yet why does it never freeze?",
            "chapters": ["Jupiter's Cracked Moon", "Why the Ocean Never Freezes", "Hydrothermal Vents in Darkness", "Inside NASA's Europa Clipper", "Chemical Fingerprints of Life", "Enceladus: The Rival Ocean"],
            "angles": ["Tidal flexing heat driven by Jupiter's massive gravity", "Direct parallel to sunless deep-sea vents on Earth", "How Europa Clipper samples water plumes without landing"],
            "shorts": ["This moon of Jupiter holds twice as much water as Earth", "How alien life could survive in total darkness under 20km of ice"],
        },
    },
    {
        "id": 15,
        "pillar": "Física do Tempo (Outlier 2.35x PT — 1.4M views)",
        "viral_proof": "Ciência Todo Dia 2.35x (1.4M views) — When TIME DISAPPEARS!",
        "sources": ["NASA Optical Clocks", "NIST Atomic Clock", "Einstein Relativity"],
        "visual_seed": "spacetime curvature gravity clock space",
        "pt": {
            "title": "Quando o Tempo Desaparece: Como a Gravidade Quebra Seu Relógio",
            "thumb": "ZERO SEGUNDOS",
            "hook": "Sem a fórmula de Einstein de 1915, seu GPS erraria 11 quilômetros por dia — mas existem lugares no universo onde o tempo desaparece?",
            "chapters": ["O Tempo Não É Igual em Todo Lugar", "A Prova do GPS no Seu Bolso", "Relógios Atômicos em 1 Milímetro", "Onde o Tempo Praticamente Para", "A Equação Que Eliminou o Tempo", "O Tempo Existe Mesmo?"],
            "angles": ["Experimento real do NIST medindo dilatação do tempo em 1 milímetro de altura", "A equação de Wheeler-DeWitt na gravidade quântica onde a variável tempo some", "Por que para um fóton viajando à velocidade da luz o tempo não passa"],
            "shorts": ["Para a luz, cruzar o universo inteiro leva exatamente zero segundos", "O tempo passa mais rápido na sua cabeça do que nos seus pés"],
        },
        "en": {
            "title": "When Time Disappears: How Gravity Breaks Your Clock",
            "thumb": "ZERO SECONDS",
            "hook": "Without Einstein's 1915 equation, your phone's GPS would miss by 7 miles every day — yet are there places where time vanishes?",
            "chapters": ["Time Isn't Universal", "The GPS Proof in Your Pocket", "Measuring 1 Millimeter of Time", "Where Time Nearly Freezes", "The Equation Where Time Vanishes", "Is Time Even Fundamental?"],
            "angles": ["NIST atomic clock experiment measuring time shift across 1 millimeter", "The Wheeler-DeWitt equation in quantum gravity where time disappears", "Why a photon experiences zero time crossing the entire universe"],
            "shorts": ["For a beam of light, crossing the universe takes zero seconds", "Time literally ticks faster at your head than at your feet"],
        },
    },
    {
        "id": 16,
        "pillar": "Mistérios Reais da Ciência (Outlier #1: 16.46x EN!)",
        "viral_proof": "Anton Petrov #1 MEGA-OUTLIER 16.46x (4.0M views) — Chornobyl Animals",
        "sources": ["Science Advances (2023/2024)", "Columbia University / Princeton", "Nature"],
        "visual_seed": "abandoned misty forest glowing science radiation nature",
        "pt": {
            "title": "Chernobyl: Por Que Os Animais Não Estão Virando Mutantes",
            "thumb": "40 ANOS DEPOIS",
            "hook": "40 anos após o desastre nuclear de 1986, cientistas analisaram o DNA dos animais em Chernobyl — mas por que eles não viraram mutantes?",
            "chapters": ["A Zona Que Deveria Estar Morta", "O DNA dos Cães e Lobos de Chernobyl", "Os Sapos Que Mudaram de Cor", "Fungos Que 'Comem' Radiação", "Por Que a Evolução Acelerou Ali", "O Que Isso Ensina Para Viagens a Marte"],
            "angles": ["Desmistificando Hollywood: seleção natural rápida e resistência genética real ao câncer", "Os fungos radiotróficos de Chernobyl testados pela NASA na Estação Espacial", "Como a ausência humana transformou a zona num laboratório evolutivo único"],
            "shorts": ["Os fungos de Chernobyl se alimentam de radiação — e a NASA testou no espaço", "Cientistas sequenciaram lobos de Chernobyl e acharam resistência ao câncer"],
        },
        "en": {
            "title": "Animals in Chornobyl Aren't Mutating, Something Stranger Happened",
            "thumb": "40 YEARS LATER",
            "hook": "40 years after 1986's nuclear disaster, scientists sequenced DNA inside Chornobyl — yet why didn't the animals become monsters?",
            "chapters": ["The Zone Meant to Be Dead", "Inside Chornobyl's Wolf & Dog DNA", "The Frogs That Turned Pitch Black", "Fungi That Feed on Radiation", "Rapid Evolution Without Humans", "What NASA Learned for Mars"],
            "angles": ["Debunking Hollywood mutants: rapid natural selection and cancer-resistant wolf genomes", "Radiotrophic Chornobyl fungi tested by NASA aboard the ISS", "How removing humans turned a disaster zone into an evolutionary lab"],
            "shorts": ["Chornobyl fungi literally feed on radiation — and NASA tested them in space", "Scientists found cancer-resistant mutations in Chornobyl's wild wolves"],
        },
    },
    {
        "id": 17,
        "pillar": "Exoplanetas Extremos (Evergreen Alto CTR)",
        "viral_proof": "Evergreen High-CTR — Extreme Alien Weather & JWST Spectra",
        "sources": ["NASA Exoplanet Archive", "ESA", "Hubble/JWST"],
        "visual_seed": "alien exoplanet storm atmosphere space",
        "pt": {
            "title": "O Planeta Azul Onde Chove Vidro a 8 Mil Km Por Hora",
            "thumb": "INFERNO NO ESPAÇO",
            "hook": "A 64 anos-luz da Terra, o planeta HD 189733 parece um paraíso azul — mas por que lá chove vidro a 8.000 km/h?",
            "chapters": ["O Falso Planeta Azul", "HD 189733 b por Dentro", "Mundos de Lava e Ferro Derretido", "O Planeta de Diamante e Grafite", "Mundos Oceânicos Sem Terra Firme", "O Que Isso Diz Sobre a Terra"],
            "angles": ["Contraste visual: parece a Terra de longe, mas é um liquidificador de silicato", "Como o espectro de luz revela o clima de um planeta sem visitá-lo", "Por que a Terra é estatisticamente um oásis raríssimo"],
            "shorts": ["Esse planeta azul parece a Terra, mas lá chove vidro a 8.000 km/h", "O exoplaneta onde chove ferro líquido todo entardecer"],
        },
        "en": {
            "title": "The Blue Planet Where Molten Glass Rains Sideways",
            "thumb": "5400 MPH WINDS",
            "hook": "64 light-years from Earth, Hubble spotted a gorgeous blue world — yet why does molten glass rain sideways at 5,400 mph there?",
            "chapters": ["The Deceptive Blue World", "Inside HD 189733 b", "Planets of Liquid Iron Rain", "Carbon & Diamond Worlds", "Endless Ocean Exoplanets", "How Rare Is Earth Really?"],
            "angles": ["Visual contrast: Earth-like blue color hiding a silicate nightmare", "How transit spectroscopy reads alien weather from light-years away", "Why Earth's calm atmosphere is a cosmic lottery ticket"],
            "shorts": ["This blue planet looks like Earth, but it rains glass at 5,400 mph", "The exoplanet where liquid iron falls from the sky every night"],
        },
    },
    {
        "id": 18,
        "pillar": "Física Extrema (Evergreen Alto CTR)",
        "viral_proof": "Evergreen High-CTR — Cosmic Threats Countdown",
        "sources": ["NASA Astrophysics", "ESA XMM-Newton", "Phys.org"],
        "visual_seed": "neutron star magnetar gamma ray burst space",
        "pt": {
            "title": "Os 5 Objetos Mais Mortais do Universo (Sem Buraco Negro)",
            "thumb": "PERIGO EXTREMO",
            "hook": "Um magnetar a 1.000 quilômetros da Terra rasgaria seus átomos antes de você piscar — mas quais outros 4 objetos da NASA desafiam toda a física?",
            "chapters": ["Além dos Buracos Negros", "1. Magnetares e Terremotos Estelares", "2. Explosões de Raios Gama", "3. Planetas Órfãos na Escuridão", "4. Estrelas de Hipervelocidade", "5. O Decaimento do Falso Vácuo"],
            "angles": ["Escala crescente de perigo: de local (planeta) até cósmico (universo inteiro)", "Comparação da densidade de uma estrela de nêutrons com o Monte Everest numa colher", "O que realmente ameaça a Terra hoje versus o que é só teoria"],
            "shorts": ["O objeto mais magnético do universo destruiria seus átomos a 1000 km", "O fenômeno que poderia apagar o universo inteiro na velocidade da luz"],
        },
        "en": {
            "title": "5 Deadliest Objects in Space (Not Black Holes)",
            "thumb": "EXTREME DANGER",
            "hook": "One magnetar 1,000 kilometers from Earth would shred your atoms instantly — yet what 4 deadlier objects in NASA's catalog break physics?",
            "chapters": ["Beyond Black Holes", "1. Magnetars & Starquakes", "2. Gamma-Ray Bursts", "3. Rogue Planets in the Dark", "4. Hypervelocity Stars", "5. False Vacuum Decay"],
            "angles": ["Escalating danger scale from planetary to universe-ending physics", "Neutron star density analogy: Mount Everest inside a teaspoon", "Separating real cosmic threats from pure theoretical physics"],
            "shorts": ["This star's magnetic field can shred atoms from 1000 km away", "The cosmic explosion bright enough to sterilize a planet"],
        },
    },
    {
        "id": 19,
        "pillar": "Crise na Física Atual (Hype JWST 2026)",
        "viral_proof": "Ongoing 2025/2026 JWST + DESI Dark Energy Crisis",
        "sources": ["NASA Hubble & JWST", "DESI Collaboration", "Nature Astronomy"],
        "visual_seed": "expanding universe galaxies redshift telescope",
        "pt": {
            "title": "A Tensão de Hubble: Por Que o Universo Expande Rápido Demais?",
            "thumb": "A CONTA NÃO FECHA",
            "hook": "2 métodos perfeitos dão velocidades diferentes para a expansão do universo — mas se o Hubble e o Webb não erraram, nossa física quebrou?",
            "chapters": ["O Número Que Decide o Universo", "Método 1: A Luz do Big Bang", "Método 2: Estrelas e Supernovas", "O Veredito do James Webb", "A Energia Escura Está Enfraquecendo?", "Estamos Perto de Uma Nova Física"],
            "angles": ["Analogia do velocímetro: dois radares calibrados marcando 67 km/h e 73 km/h pro mesmo carro", "Por que o James Webb eliminou a desculpa de erro de lente do Hubble", "O que os novos dados do DESI revelam sobre a energia escura mutável"],
            "shorts": ["O James Webb confirmou a maior crise da física moderna", "Por que o universo está expandindo mais rápido do que deveria"],
        },
        "en": {
            "title": "The Hubble Tension: Why the Universe Expands Too Fast",
            "thumb": "PHYSICS CRISIS",
            "hook": "2 rock-solid measurements of cosmic expansion disagree by 10% — yet if Hubble and James Webb aren't wrong, what broke physics?",
            "chapters": ["The Number Ruling the Cosmos", "Method 1: Baby Universe Light", "Method 2: Nearby Supernovae", "James Webb's Verdict", "Is Dark Energy Weakening?", "On the Brink of New Physics"],
            "angles": ["Speedometer analogy: two calibrated radars reading 67 vs 73 for the same car", "How Webb ruled out telescope crowding errors", "Why DESI's evolving dark energy data could rewrite cosmology"],
            "shorts": ["James Webb just confirmed physics' biggest unsolved crisis", "Why two perfect measurements of the universe disagree"],
        },
    },
    {
        "id": 20,
        "pillar": "Mistérios Reais da Terra & Espaço (Alto CTR Brasil + Global)",
        "viral_proof": "High Geo-CTR in PT-BR + NASA/ESA Swarm 2025/2026 Anomaly Split",
        "sources": ["NASA Earth Observatory", "ESA Swarm Mission", "Nature Geoscience"],
        "visual_seed": "earth magnetic field aurora solar storm space",
        "pt": {
            "title": "A Anomalia do Atlântico Sul: A Rachadura no Escudo da Terra",
            "thumb": "BEM ACIMA DO BRASIL",
            "hook": "Acima do Brasil há uma rachadura no escudo da Terra que trava satélites da NASA a 500 km — mas o campo magnético vai inverter?",
            "chapters": ["O Escudo Invisível do Planeta", "A Rachadura Sobre o Brasil", "Por Que Satélites Travam Ali", "O Que Acontece no Núcleo da Terra", "O Campo Vai Inverter?", "Tempestades Solares e Nosso Futuro"],
            "angles": ["Conexão geográfica direta com o Brasil/América do Sul (altíssimo CTR em PT-BR!)", "Por que o Telescópio Hubble evita coletar dados ao cruzar a anomalia", "Desmistificando o pânico: o que realmente acontece numa inversão de polos"],
            "shorts": ["A NASA precisa proteger satélites quando eles passam em cima do Brasil", "O ponto fraco no campo magnético da Terra está se dividindo em dois"],
        },
        "en": {
            "title": "The South Atlantic Anomaly: Earth's Growing Magnetic Dent",
            "thumb": "SHIELD CRACKING",
            "hook": "300 miles above South America, a dent in Earth's magnetic field glitches NASA's Hubble Telescope — yet are Earth's poles flipping?",
            "chapters": ["Earth's Invisible Shield", "The Dent Over the South Atlantic", "Why Satellites Glitch There", "Deep Inside Earth's Liquid Core", "Are the Poles Flipping?", "Solar Storms & Our Grid"],
            "angles": ["Real operational impact on the ISS and Hubble Space Telescope", "How swirling liquid iron 3,000 km underground creates the dent", "Separating real pole-reversal science from doomsday myths"],
            "shorts": ["Why NASA satellites glitch every time they fly over South America", "Earth's magnetic shield has a growing weak spot — here's why"],
        },
    },
]


def build_editorial_season() -> dict:
    init_db()
    ed_dir = BASE_DIR / "editorial"
    ed_dir.mkdir(parents=True, exist_ok=True)

    enriched = []
    md_lines = [
        "# Temporada 1 v2.0 — 20 Episódios Atualizados com Pesquisa Viral Real (`yt-dlp`)",
        "",
        "Plano editorial completo para **2 meses de operação** (20 vídeos longos de 10–12 min + **40 Shorts derivados**), calibrado com **289 vídeos e 76 outliers reais** de `Astrum`, `Cool Worlds`, `Kurzgesagt`, `Veritasium`, `Epic Spaceman`, `Anton Petrov`, `Ciência Todo Dia`, `Space Today` e `Ponto em Comum`.",
        "",
        "## Como produzir qualquer episódio da lista em 1 comando",
        "```powershell",
        r'.\.venv\Scripts\python.exe -u run_pipeline.py --editorial-id 1 --langs pt-BR en-US',
        "```",
        "",
        "---",
        "",
        "## Resumo Executivo & Notas de QA Automático",
        "",
        "| # | Pilar / Prova Viral | Título PT-BR | Capa PT-BR | Hook PT | TT PT | Título EN-US | Capa EN-US | Hook EN | TT EN |",
        "| :-: | :--- | :--- | :--- | :-: | :-: | :--- | :--- | :-: | :-: |",
    ]

    below_90 = []
    for ep in EPISODES:
        pt_hook = score_hook(ep["pt"]["hook"], lang="pt-BR")
        en_hook = score_hook(ep["en"]["hook"], lang="en-US")
        pt_lint = lint_title_thumb(ep["pt"]["title"], ep["pt"]["thumb"], lang="pt-BR")
        en_lint = lint_title_thumb(ep["en"]["title"], ep["en"]["thumb"], lang="en-US")

        if min(pt_hook["score"], en_hook["score"], pt_lint["score"], en_lint["score"]) < 90:
            below_90.append({
                "id": ep["id"],
                "pt_h": pt_hook["score"], "pt_tt": pt_lint["score"], "pt_w": pt_lint["warnings"],
                "en_h": en_hook["score"], "en_tt": en_lint["score"], "en_w": en_lint["warnings"],
            })

        item = dict(ep)
        item["qa"] = {
            "pt_hook_score": pt_hook["score"],
            "pt_title_thumb_score": pt_lint["score"],
            "pt_warnings": pt_lint["warnings"],
            "en_hook_score": en_hook["score"],
            "en_title_thumb_score": en_lint["score"],
            "en_warnings": en_lint["warnings"],
        }
        enriched.append(item)

        fp = hashlib.sha256(f"editorial_s1_{ep['id']}".encode()).hexdigest()[:24]
        summary_blob = (
            f"EP #{ep['id']} ({ep['pillar']} | Proof: {ep.get('viral_proof', '')}). "
            f"Hook EN: {ep['en']['hook']} | "
            f"Chapters: {', '.join(ep['en']['chapters'])} | "
            f"Angles: {' ; '.join(ep['en']['angles'])} | "
            f"Sources: {', '.join(ep['sources'])}"
        )
        save_topic(
            fingerprint=fp,
            source=f"Editorial S1 #{ep['id']:02d}",
            title=ep["en"]["title"],
            summary=summary_blob,
            url="",
            score=round(110.0 - ep["id"] * 0.5, 2),
        )

        md_lines.append(
            f"| {ep['id']:02d} | {ep['pillar']} | {ep['pt']['title']} | `{ep['pt']['thumb']}` | **{pt_hook['score']}** | **{pt_lint['score']}** | {ep['en']['title']} | `{ep['en']['thumb']}` | **{en_hook['score']}** | **{en_lint['score']}** |"
        )

    md_lines += ["", "---", "", "## Fichas Completas de Produção (20 Episódios + 40 Shorts)", ""]
    for ep in enriched:
        md_lines += [
            f"### Episódio {ep['id']:02d} — {ep['pt']['title']} / *{ep['en']['title']}*",
            f"- **Pilar:** {ep['pillar']} | **Prova Viral (`yt-dlp`):** {ep.get('viral_proof', 'Evergreen')}",
            f"- **Fontes:** {', '.join(ep['sources'])}",
            f"- **Capas (QA PT {ep['qa']['pt_title_thumb_score']}/100 | EN {ep['qa']['en_title_thumb_score']}/100):** `{ep['pt']['thumb']}` / `{ep['en']['thumb']}`",
            f"- **Gancho PT-BR (Nota {ep['qa']['pt_hook_score']}/100):** *\"{ep['pt']['hook']}\"*",
            f"- **Gancho EN-US (Nota {ep['qa']['en_hook_score']}/100):** *\"{ep['en']['hook']}\"*",
            f"- **Capítulos (10–12 min):** {' → '.join(ep['pt']['chapters'])}",
            f"- **3 Ângulos Autorais (anti-Conteúdo Não Original):**",
        ]
        for ang in ep["pt"]["angles"]:
            md_lines.append(f"  - {ang}")
        md_lines.append(f"- **2 Shorts Derivados (PT-BR):** (1) {ep['pt']['shorts'][0]} | (2) {ep['pt']['shorts'][1]}")
        md_lines.append("")

    json_path = ed_dir / "20_episodios_prontos.json"
    md_path = ed_dir / "PLANO_20_EPISODIOS.md"
    json_path.write_text(json.dumps(enriched, ensure_ascii=False, indent=2), encoding="utf-8")
    md_path.write_text("\n".join(md_lines), encoding="utf-8")

    return {
        "episodes_count": len(enriched),
        "below_90_count": len(below_90),
        "below_90": below_90,
        "min_hook_pt": min(e["qa"]["pt_hook_score"] for e in enriched),
        "min_hook_en": min(e["qa"]["en_hook_score"] for e in enriched),
        "avg_hook_pt": round(sum(e["qa"]["pt_hook_score"] for e in enriched) / len(enriched), 1),
        "avg_hook_en": round(sum(e["qa"]["en_hook_score"] for e in enriched) / len(enriched), 1),
        "avg_tt_pt": round(sum(e["qa"]["pt_title_thumb_score"] for e in enriched) / len(enriched), 1),
        "avg_tt_en": round(sum(e["qa"]["en_title_thumb_score"] for e in enriched) / len(enriched), 1),
    }


if __name__ == "__main__":
    print(json.dumps(build_editorial_season(), ensure_ascii=False, indent=2))

(() => {
  const root = document.documentElement;
  const isHome = location.pathname.endsWith('/') || location.pathname.endsWith('/index.html');
  const savedTheme = localStorage.getItem('portfolio-theme');
  if (savedTheme === 'light') root.dataset.theme = 'light';

  const header = document.querySelector('.header-inner');
  if (header && !document.querySelector('.header-tools')) {
    const tools = document.createElement('div');
    tools.className = 'header-tools';
    tools.innerHTML = '<a class="header-github" href="https://github.com/himmelmin" target="_blank" rel="noopener noreferrer" aria-label="GitHub 프로필 열기">GitHub</a><button class="header-tool" id="theme-toggle" type="button" aria-label="라이트 모드로 전환" aria-pressed="false">☼</button>';
    header.querySelector('.header-github')?.remove();
    header.append(tools);
  }
  const themeButton = document.getElementById('theme-toggle');
  function updateThemeButton() {
    const light = root.dataset.theme === 'light';
    if (!themeButton) return;
    themeButton.textContent = light ? '☾' : '☼';
    themeButton.setAttribute('aria-label', light ? '다크 모드로 전환' : '라이트 모드로 전환');
    themeButton.setAttribute('aria-pressed', String(light));
  }
  updateThemeButton();
  themeButton?.addEventListener('click', () => {
    root.dataset.theme = root.dataset.theme === 'light' ? 'dark' : 'light';
    localStorage.setItem('portfolio-theme', root.dataset.theme);
    updateThemeButton();
  });

  document.getElementById('copyright-year')?.replaceChildren(String(new Date().getFullYear()));

  const filters = [...document.querySelectorAll('[data-filter]')];
  const projects = [...document.querySelectorAll('.project[data-category]')];
  filters.forEach((button) => button.addEventListener('click', () => {
    const category = button.dataset.filter;
    filters.forEach((item) => {
      const active = item === button;
      item.classList.toggle('is-active', active);
      item.setAttribute('aria-pressed', String(active));
    });
    projects.forEach((project) => {
      project.hidden = category !== 'all' && !project.dataset.category.split(' ').includes(category);
    });
  }));

  if ('IntersectionObserver' in window && isHome) {
    const links = [...document.querySelectorAll('.primary-nav a[href^="#"]')];
    const sections = links.map((link) => document.querySelector(link.getAttribute('href'))).filter(Boolean);
    const observer = new IntersectionObserver((entries) => {
      entries.forEach(({ target, isIntersecting }) => {
        if (!isIntersecting) return;
        links.forEach((link) => {
          if (link.getAttribute('href') === `#${target.id}`) link.setAttribute('aria-current', 'true');
          else link.removeAttribute('aria-current');
        });
      });
    }, { rootMargin: '-20% 0px -65% 0px' });
    sections.forEach((section) => observer.observe(section));
  }

  const overlay = document.createElement('dialog');
  overlay.className = 'image-lightbox';
  overlay.setAttribute('aria-label', '이미지 확대 보기');
  overlay.innerHTML = '<button type="button" aria-label="닫기">×</button><img alt="">';
  document.body.append(overlay);
  overlay.querySelector('button').addEventListener('click', () => overlay.close());
  overlay.addEventListener('click', (event) => { if (event.target === overlay) overlay.close(); });
  document.querySelectorAll('.media-library img,.case-evidence img,.kiosk-visual img').forEach((img) => {
    img.classList.add('zoomable-image');
    img.tabIndex = 0;
    img.setAttribute('role', 'button');
    img.setAttribute('aria-label', `${img.alt} 확대 보기`);
    const open = () => {
      overlay.querySelector('img').src = img.currentSrc || img.src;
      overlay.querySelector('img').alt = img.alt;
      overlay.showModal();
    };
    img.addEventListener('click', open);
    img.addEventListener('keydown', (event) => { if (event.key === 'Enter' || event.key === ' ') { event.preventDefault(); open(); } });
  });

  if (!isHome) return;
  const translations = {
    navHome: 'Home', navAbout: 'About', navSkills: 'Skills', navProjects: 'Projects', navResearch: 'Research', navExperience: 'Experience', navContact: 'Contact',
    heroSlogan: 'Read with cameras. Move with robots.',
    heroIntro: 'I turn visual information into decisions and robotic action. After working on library label recognition and drone control, I am now testing AutoCar 3G on a real vehicle and exploring point-to-point movement in MuJoCo.',
    viewProjects: 'View Projects', highlightsProjects: 'Projects', highlightsAwards: 'Awards', highlightsGlobal: 'Overseas programs', highlightsFocus: 'Development focus'
  };
  const translated = [...document.querySelectorAll('[data-i18n]')].map((el) => ({ el, original: el.textContent }));
  const englishCopy = {
    '#about-title': ['Explore.<br>Build.<br><em>Verify.</em>'],
    '.hero-affiliation': ['Department of Artificial Intelligence, Jeonju University'],
    '.about-lead': ['I study artificial intelligence and software development at Jeonju University. I am interested in turning information captured by cameras into decisions and movement in the real world. My work spans computer vision, robotics, simulation, and manufacturing automation.'],
    '.about-content > p:not(.about-lead)': ['I separate input data, decision criteria, and outputs in each project. I document what I have verified and define the next experiment for results that have not yet been measured.'],
    '.method-list strong': ['Break problems into stages', 'Keep reviewable evidence', 'Separate results from plans'],
    '.method-list span': ['I test library label detection and OCR separately, as well as drone detection and movement commands.', 'I publish detection images, OCR review sheets, real vehicle footage, and test code.', 'I distinguish measured results from future work in drone evaluation and MuJoCo experiments.'],
    '#skills-title': ['Skills proven<br>through <em>projects.</em>'],
    '.skills-section .section-description': ['Each tool below is linked to a project where I actually used it.'],
    '.skill-grid h3': ['Read and interpret images', 'Connect perception to motion', 'Validate in simulation'],
    '.skill-grid a': ['Library label detection and OCR', 'Drone object detection', 'Drone lateral control', 'Vehicle driving and sensors', 'Initial driving and A-to-B experiment'],
    '#work-title': ['From perception<br>to <em>action.</em>'],
    '.work-section .section-description': ['I present actual evidence, my contributions, verified results, and the next experiment for each project.'],
    '.project-filters button:first-child': ['All'],
    '.project-robot .tag-list li:nth-child(2)': ['Camera · LiDAR'],
    '.project-info h3': ['AI Library Label Detection', 'Drone Object Tracking and Control', 'AutoCar 3G Autonomous Driving', 'Motion Search Kiosk'],
    '.project-library .project-info > p:not(.project-index):not(.project-english)': ['To locate a book, its small spine label must first be read. I annotated 421 labels in 67 shelf images and connected detection, OCR, and spreadsheet review.'],
    '.project-drone .project-info > p:not(.project-index):not(.project-english)': ['I linked the center of a YOLOv3-tiny detection box to 30 cm left and right movement commands for a Tello drone.'],
    '.project-robot .project-info > p:not(.project-index):not(.project-english)': ['The long-term goal is material transport in a smart factory. After basic real-vehicle driving and an initial Webots test, I now use MuJoCo for simulation.'],
    '.project-kiosk .project-info > p:not(.project-index):not(.project-english)': ['In this two-person team project, I trained and evaluated YOLO26n and YOLO26s gesture detectors for 50 epochs. Their independent HaGRID test mAP50 scores were 0.9981 and 0.9966. The team has published a web demo; real webcam usability remains under review.'],
    '.project-facts dt': ['My role', 'Verified result', 'My role', 'Verified result', 'My role', 'Completed', 'In progress', 'My role', 'Verified result'],
    '.project-facts dd': ['Label detection and OCR', '21 validation images during training · detection mAP50 0.916', 'Object detection and drone control', 'Left/right movement demonstrated · quantitative evaluation pending', 'Environment setup · vehicle and sensor checks · MuJoCo experiment', 'Vehicle setup and basic driving test', 'MuJoCo A-to-B movement experiment', 'Gesture data · model training · evaluation', 'YOLO26n and YOLO26s trained and independently tested'],
    '.project-link': ['View project details', 'View project details', 'View project details', 'View project details'],
    '#research-title': ['Experiment.<br><em>Improve.</em>'],
    '.research-section .section-description': ['Documented technical experiments and ongoing validation from my projects.'],
    '.research-list h3': ['Webots virtual vehicle test', 'MuJoCo A-to-B movement'],
    '.research-list p': ['I moved a BMW X5 example vehicle with a speed setting of 20. This was an initial simulator check; MuJoCo is now the primary environment.', 'After checking AutoCar 3G hardware, I am testing point-to-point movement with NB2 + SLAMD. Travel time and success rate have not yet been measured.'],
    '.research-list a': ['Read experiment log', 'View current status'],
    '#awards-title': ['A record of<br><em>challenges.</em>'],
    '.awards-section .section-description': ['Team and individual awards, listed by year.'],
    '.award-item h3': ['Jeonbuk University Digital Creative Talent Competition', 'AI Training Data Hackathon', '3rd CDS Big Data Competition', 'AI Convergence Industry–Academia Hackathon'],
    '.award-item p': ['Team award', 'Team award · high-frequency interface error correction data', 'Individual award', 'Team award'],
    '.award-item strong': ['Encouragement Award', 'Encouragement Award', 'Encouragement Award', 'Bronze Award'],
    '#learning-title': ['Always<br><em>learning.</em>'],
    '.learning-section .section-description': ['Education programs and training completed in Korea and abroad.'],
    '.learning-card:nth-child(3) h3': ['1st CO-Week Academy'],
    '.learning-card:nth-child(3) p': ['780 minutes in AI and robotics · National Research Foundation of Korea'],
    '#contact-title': ['Explore the<br><em>source.</em>'],
    '.contact-section > p:not(.section-label)': ['The source for this portfolio and the published vehicle test code are available in the repository. Visit my GitHub profile for other public repositories.'],
    '.contact-actions a': ['Portfolio repository', 'GitHub profile'],
    '.footer-inner nav a': ['About', 'Projects', 'Experience', 'GitHub'],
    '.footer-inner > a:last-child': ['Back to top']
  };
  const copyTargets = Object.entries(englishCopy).flatMap(([selector, values]) =>
    [...document.querySelectorAll(selector)].map((el, index) => ({ el, original: el.innerHTML, english: values[index] }))
  ).filter((item) => item.english);
  const languageButton = document.getElementById('language-toggle');
  let english = false;
  function setEnglish(value) {
    english = value;
    translated.forEach(({ el, original }) => { el.textContent = english ? translations[el.dataset.i18n] : original; });
    copyTargets.forEach(({ el, original, english: value }) => { el.innerHTML = english ? value : original; });
    root.lang = english ? 'en' : 'ko';
    languageButton.textContent = english ? 'KO' : 'EN';
    languageButton.setAttribute('aria-label', english ? '한국어로 전환' : 'Switch to English');
    languageButton.setAttribute('aria-pressed', String(english));
    localStorage.setItem('portfolio-language', english ? 'en' : 'ko');
  }
  if (languageButton) {
    if (localStorage.getItem('portfolio-language') === 'en') setEnglish(true);
    languageButton.addEventListener('click', () => setEnglish(!english));
  }
})();

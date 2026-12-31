const elements = {
  currentDate: document.querySelector('#current-date'),
  storyCount: document.querySelector('#story-count'),
  loading: document.querySelector('#loading-status'),
  error: document.querySelector('#error-status'),
  lead: document.querySelector('#lead'),
  leadLink: document.querySelector('#lead-link'),
  leadTitle: document.querySelector('#lead-title'),
  leadSource: document.querySelector('#lead-source'),
  newsGrid: document.querySelector('#news-grid'),
};

const dateFormatter = new Intl.DateTimeFormat('en-US', {
  month: 'short',
  day: 'numeric',
  year: 'numeric',
});
const updatedFormatter = new Intl.DateTimeFormat('en-US', {
  month: 'short',
  day: 'numeric',
  year: 'numeric',
  hour: 'numeric',
  minute: '2-digit',
  timeZoneName: 'short',
});

function validHttpUrl(value) {
  if (typeof value !== 'string') return null;
  try {
    const url = new URL(value);
    return url.protocol === 'http:' || url.protocol === 'https:' ? url.href : null;
  } catch {
    return null;
  }
}

function cleanText(value, fallback = '') {
  return typeof value === 'string' && value.trim() ? value.trim() : fallback;
}

function parseDate(value) {
  const timestamp = Date.parse(value);
  return Number.isFinite(timestamp) ? new Date(timestamp) : null;
}

function hostName(url) {
  return new URL(url).hostname.replace(/^www\./, '').toUpperCase();
}

function relativeTime(date, referenceDate) {
  if (!date || !referenceDate) return '';
  const elapsedMinutes = Math.floor((referenceDate - date) / 60000);
  if (elapsedMinutes < 0) return 'JUST IN';
  if (elapsedMinutes < 60) return `${Math.max(1, elapsedMinutes)} MIN AGO`;
  const elapsedHours = Math.floor(elapsedMinutes / 60);
  if (elapsedHours < 24) return `${elapsedHours} HR AGO`;
  return dateFormatter.format(date);
}

function isNew(date, referenceDate) {
  if (!date || !referenceDate) return false;
  const age = referenceDate - date;
  return age >= 0 && age <= 24 * 60 * 60 * 1000;
}

function makeStory(item, referenceDate) {
  const url = validHttpUrl(item?.url);
  const title = cleanText(item?.title);
  if (!url || !title) return null;

  const published = parseDate(item.ts);
  const listItem = document.createElement('li');
  listItem.className = 'story';

  const link = document.createElement('a');
  link.className = 'story-link';
  link.href = url;
  link.target = '_blank';
  link.rel = 'noopener noreferrer';
  link.textContent = title;
  listItem.append(link);

  if (isNew(published, referenceDate)) {
    const badge = document.createElement('span');
    badge.className = 'new-badge';
    badge.textContent = 'NEW';
    badge.setAttribute('aria-label', 'New in the last 24 hours');
    listItem.append(document.createTextNode(' '), badge);
  }

  const meta = document.createElement('div');
  meta.className = 'story-meta';
  const source = document.createElement('span');
  source.textContent = cleanText(item.source, hostName(url));
  meta.append(source);

  const timeText = relativeTime(published, referenceDate);
  if (timeText) {
    const time = document.createElement('time');
    time.dateTime = published.toISOString();
    time.textContent = timeText;
    meta.append(time);
  }
  listItem.append(meta);
  return listItem;
}

function makeSectionMedia(title) {
  if (!['CHUDS VS SHITLIBS', 'CULTURE WAR', 'YOU LIVE IN A SHITHOLE COUNTRY', 'WAR ON CUBA - BECAUSE DJT IS IN THE EPSTEIN FILES', 'MILITARY INDUSTRIAL COMPLEX', 'PETE HEGSETH: REPORTED DRUNKENNESS, RAPE ALLEGATION & MILITARY LEGALITY', 'SETTLER COLONIAL STATE GENOCIDE', 'EPSTEIN', 'ICE IS A DRESS REHEARSAL FOR STATE REPRESSION'].includes(title)) return null;

  const container = document.createElement('div');
  container.className = 'section-media';

  if (title === 'ICE IS A DRESS REHEARSAL FOR STATE REPRESSION') {
    container.classList.add('section-media-trio');
    const images = [
      ['./ice-1-square.png', 'Person in a knit cap and red scarf seated behind the wheel of a car', 205],
      ['./ice-2-square.png', 'Smiling bearded person with glasses in blue medical scrubs beside an American flag', 403],
      ['./ice-3-square.png', 'Smiling person wearing a backward turquoise cap and matching hoodie', 475],
    ];
    for (const [src, alt, size] of images) {
      const image = document.createElement('img');
      image.src = src;
      image.alt = alt;
      image.width = size;
      image.height = size;
      image.loading = 'lazy';
      image.decoding = 'async';
      container.append(image);
    }
    return container;
  }

  if (title === 'EPSTEIN') {
    container.classList.add('section-media-single');
    const image = document.createElement('img');
    image.src = './epstein-meme.png';
    image.alt = 'Photograph of Jeffrey Epstein and Donald Trump standing together';
    image.width = 860;
    image.height = 573;
    image.loading = 'lazy';
    image.decoding = 'async';
    container.append(image);
    return container;
  }

  if (title === 'SETTLER COLONIAL STATE GENOCIDE') {
    container.classList.add('section-media-single');
    const image = document.createElement('img');
    image.src = './settler-colonial-meme.png';
    image.alt = 'Social media post reading: I read somewhere that if you repeat a lie enough times, it becomes Israel.';
    image.width = 680;
    image.height = 529;
    image.loading = 'lazy';
    image.decoding = 'async';
    container.append(image);
    return container;
  }

  if (title === 'PETE HEGSETH: REPORTED DRUNKENNESS, RAPE ALLEGATION & MILITARY LEGALITY') {
    container.classList.add('section-media-single');
    const image = document.createElement('img');
    image.src = './hegseth-meme.png';
    image.alt = 'Two-panel image of Pete Hegseth drinking from a bottle and speaking';
    image.width = 796;
    image.height = 796;
    image.loading = 'lazy';
    image.decoding = 'async';
    container.append(image);
    return container;
  }

  if (title === 'MILITARY INDUSTRIAL COMPLEX') {
    container.classList.add('section-media-single');
    const video = document.createElement('video');
    video.autoplay = true;
    video.muted = true;
    video.loop = true;
    video.controls = true;
    video.playsInline = true;
    video.preload = 'auto';
    video.width = 720;
    video.height = 824;
    video.setAttribute('aria-label', 'Autoplaying Military Industrial Complex video meme');

    const source = document.createElement('source');
    source.src = './military-industrial-complex.mp4';
    source.type = 'video/mp4';
    video.append(source);

    const fallback = document.createElement('a');
    fallback.href = './military-industrial-complex.mp4';
    fallback.textContent = 'Watch the video';
    video.append(fallback);
    container.append(video);
    return container;
  }

  if (title === 'WAR ON CUBA - BECAUSE DJT IS IN THE EPSTEIN FILES') {
    container.classList.add('section-media-single');
    const image = document.createElement('img');
    image.src = './cuba-meme.webp';
    image.alt = 'Meme for the War on Cuba - Because DJT Is in the Epstein Files section';
    image.width = 972;
    image.height = 965;
    image.loading = 'lazy';
    image.decoding = 'async';
    container.append(image);
    return container;
  }

  if (title === 'YOU LIVE IN A SHITHOLE COUNTRY') {
    container.classList.add('section-media-single');
    const image = document.createElement('img');
    image.src = './country-meme.webp';
    image.alt = 'Meme for the You Live in a Shithole Country section';
    image.width = 482;
    image.height = 427;
    image.loading = 'lazy';
    image.decoding = 'async';
    container.append(image);
    return container;
  }

  if (title === 'CULTURE WAR') {
    container.classList.add('section-media-single');
    const image = document.createElement('img');
    image.src = './culture-war-meme.webp';
    image.alt = 'Cartoon of a wealthy man watching two people argue in a glass enclosure, captioned "They got you fighting a culture war to stop you from fighting a class war"';
    image.width = 546;
    image.height = 680;
    image.loading = 'lazy';
    image.decoding = 'async';
    container.append(image);
    return container;
  }

  const image = document.createElement('img');
  image.src = './chuds-meme.webp';
  image.alt = 'Three caricatured men gathered around a basement computer, one wearing a red Make America Great Again cap';
  image.width = 1080;
  image.height = 810;
  image.loading = 'lazy';
  image.decoding = 'async';
  container.append(image);

  const video = document.createElement('video');
  video.autoplay = true;
  video.muted = true;
  video.loop = true;
  video.controls = true;
  video.playsInline = true;
  video.preload = 'auto';
  video.width = 1280;
  video.height = 720;
  video.setAttribute('aria-label', 'Autoplaying video: Shitlibs all over the world today');

  const source = document.createElement('source');
  source.src = './shitlibs-today.mp4';
  source.type = 'video/mp4';
  video.append(source);

  const fallback = document.createElement('a');
  fallback.href = './shitlibs-today.mp4';
  fallback.textContent = 'Watch the video';
  video.append(fallback);
  container.append(video);
  return container;
}

function makeSection(section, referenceDate) {
  const sectionElement = document.createElement('section');
  sectionElement.className = 'news-section';

  const heading = document.createElement('h2');
  heading.className = 'section-title';
  heading.textContent = cleanText(section?.title, 'LATEST HEADLINES');
  sectionElement.append(heading);

  const media = makeSectionMedia(heading.textContent);
  if (media) sectionElement.append(media);

  const list = document.createElement('ul');
  list.className = 'story-list';
  const items = Array.isArray(section?.items) ? section.items : [];
  for (const item of items) {
    const story = makeStory(item, referenceDate);
    if (story) list.append(story);
  }
  sectionElement.append(list);
  return { element: sectionElement, count: list.children.length };
}

function renderLead(headline) {
  const url = validHttpUrl(headline?.url);
  const title = cleanText(headline?.title);
  if (!url || !title) return 0;
  elements.leadLink.href = url;
  elements.leadTitle.textContent = title;
  elements.leadSource.textContent = `Via ${hostName(url)} ↗`;
  elements.lead.hidden = false;
  return 1;
}

function renderSections(sections, referenceDate) {
  const columns = [0, 1, 2].map(() => {
    const element = document.createElement('div');
    element.className = 'news-column';
    return { element, count: 0 };
  });

  let total = 0;
  for (const section of sections) {
    if (!Array.isArray(section?.items)) continue;
    const rendered = makeSection(section, referenceDate);
    if (!rendered.count) continue;
    const target = columns.reduce((least, column) => column.count < least.count ? column : least);
    target.element.append(rendered.element);
    target.count += rendered.count;
    total += rendered.count;
  }

  const fragment = document.createDocumentFragment();
  for (const column of columns) fragment.append(column.element);
  elements.newsGrid.replaceChildren(fragment);
  elements.newsGrid.hidden = total === 0;
  return total;
}

async function loadHeadlines() {
  const hasStaticHeadlines = elements.newsGrid.children.length > 0 && !elements.newsGrid.hidden;
  elements.error.hidden = true;
  if (!hasStaticHeadlines) {
    elements.loading.hidden = false;
    elements.newsGrid.hidden = true;
    elements.lead.hidden = true;
  }

  try {
    const response = await fetch('./anticeo-news.json', { cache: 'no-store' });
    if (!response.ok) throw new Error(`News feed returned ${response.status}`);
    const data = await response.json();
    const generatedAt = parseDate(data.generated_at);
    const leadCount = renderLead(data.headline);
    const sectionCount = renderSections(Array.isArray(data.sections) ? data.sections : [], generatedAt);

    if (!leadCount && !sectionCount) throw new Error('No valid headlines were found');

    elements.storyCount.textContent = `${leadCount + sectionCount} headlines${generatedAt ? ` / Updated ${updatedFormatter.format(generatedAt)}` : ''}`;
    elements.loading.hidden = true;
  } catch (error) {
    elements.loading.hidden = true;
    if (hasStaticHeadlines) {
      console.warn('Using the static ANTICEO headlines because the live feed could not be refreshed.', error);
      return;
    }
    console.error('Unable to load ANTICEO headlines:', error);
    elements.newsGrid.hidden = true;
    elements.lead.hidden = true;
    elements.storyCount.textContent = 'Headlines unavailable';
    elements.error.textContent = 'HEADLINES COULD NOT BE LOADED. RELOAD THIS PAGE TO TRY AGAIN.';
    elements.error.hidden = false;
  }
}

elements.currentDate.textContent = dateFormatter.format(new Date());
loadHeadlines();

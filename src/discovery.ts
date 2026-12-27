export const origin = 'https://audicap.work';
export const store = 'https://chromewebstore.google.com/detail/audicap/cfalkkjbhiohkomajlelefmllnoniloo';
export const publisher = { '@type': 'Organization', '@id': origin + '/#publisher', name: 'Audicap', url: origin + '/' };

export function installLink(campaign: string) {
  const params = new URLSearchParams({
    utm_source: 'audicap_website', utm_medium: 'seo', utm_campaign: campaign
  });
  return store + '?' + params;
}

export const languageNames: Record<string,string> = {
  en: 'English', es: 'Español', pt: 'Português', 'zh-Hant': '繁體中文', fr: 'Français', de: 'Deutsch', ja: '日本語'
};

// All listed versions of the same guide must link to one another.
export function guideTranslations(slug: string) {
  const path = '/blog/' + slug + '.html';
  return ['en', 'de', 'fr', 'ja', 'x-default'].map(lang => ({
    lang, url: origin + (lang === 'en' || lang === 'x-default' ? '' : '/' + lang) + path
  }));
}

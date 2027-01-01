def post_init_hook(env):
    """Make our page the home page, but only if nobody has chosen another one."""
    website = env['website'].search([], limit=1)
    if website and not website.homepage_url:
        website.homepage_url = '/transport'


def uninstall_hook(env):
    """If one of our pages is the home page, go back to the default one before our pages are removed."""
    # The search also finds the copies that the website editor makes when a page is edited.
    pages = env['website.page'].with_context(active_test=False).search([('key', '=like', 'routeledger_website.%')])
    for website in env['website'].search([]):
        own_pages = pages.filtered(lambda page: page.website_id in (website, env['website']))
        urls = {page.url.lower() for page in own_pages.with_context(lang=website.default_lang_id.code)}
        if (website.homepage_url or '').lower() in urls:
            website.homepage_url = False

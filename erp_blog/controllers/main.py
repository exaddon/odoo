import werkzeug
from werkzeug.utils import redirect

from odoo import http, tools
from odoo.http import request
from odoo.addons.website_blog.controllers.main import WebsiteBlog
from odoo.addons.website.controllers.main import QueryURL
try:  # Odoo 17
    from odoo.addons.http_routing.models.ir_http import slug
except ImportError:  # Odoo 18+: module-level slug() was replaced by ir.http._slug()
    def slug(value):
        return value.env['ir.http']._slug(value)


class ResourcesQueryURL(QueryURL):
    """QueryURL for blog pages served under /resources.

    The stock QueryURL turns the 'blog' path arg into a '/blog/<slug>' segment,
    which gives '/blog/...' (or '/resources/blog/...' with a prefix). Rewrite it
    to '/resources/<slug>/...'.
    """

    def __init__(self, path_args=None, **args):
        super().__init__('', path_args, **args)

    def __call__(self, path=None, path_args=None, **kw):
        url = super().__call__(path=path, path_args=path_args, **kw)
        if url.startswith('/blog/'):
            url = url[len('/blog'):]
        return '/resources' + url


class BlogInherit(WebsiteBlog):

    @http.route([
        '/blog/<path:subpath>',
        '/blog',
    ], type='http', auth='public', website=True, sitemap=False)
    def blog_redirect(self, subpath=None, **kwargs):

        if not subpath:
            return redirect('/resources', code=301)

        return redirect(f'/resources/{subpath}', code=301)

    @http.route([
        '/resources',
        '/resources/page/<int:page>',
        '/resources/tag/<string:tag>',
        '/resources/tag/<string:tag>/page/<int:page>',
        '/resources/<model("blog.blog"):blog>',
        '/resources/<model("blog.blog"):blog>/page/<int:page>',
        '/resources/<model("blog.blog"):blog>/tag/<string:tag>',
        '/resources/<model("blog.blog"):blog>/tag/<string:tag>/page/<int:page>',
    ], type='http', auth="public", website=True, sitemap=True)
    def blog(self, blog=None, tag=None, page=1, search=None, **opt):
        Blog = request.env['blog.blog']
        if not blog:
            blog = Blog.search([('website_id', '=', request.website.id)], limit=1, order='sequence')
            url = QueryURL('/resources/%s' % slug(blog), search=search, **opt)()
            return request.redirect(url, code=302)

        blogs = tools.lazy(lambda: Blog.search(request.website.website_domain(), order="sequence"))

        if not blog and len(blogs) == 1:
            url = QueryURL('/resources/%s' % slug(blogs[0]), search=search, **opt)()
            return request.redirect(url, code=302)

        date_begin, date_end = opt.get('date_begin'), opt.get('date_end')

        if tag and request.httprequest.method == 'GET':
            # redirect get tag-1,tag-2 -> get tag-1
            tags = tag.split(',')
            if len(tags) > 1:
                url = ResourcesQueryURL(['blog', 'tag'], blog=blog, tag=tags[0],
                               date_begin=date_begin,
                               date_end=date_end, search=search)()
                return request.redirect(url, code=302)

        values = self._prepare_blog_values(blogs=blogs, blog=blog, tags=tag, page=page, search=search, **opt)

        # in case of a redirection need by `_prepare_blog_values` we follow it
        if isinstance(values, werkzeug.wrappers.Response):
            return values

        if blog:
            values['main_object'] = blog
        values['blog_url'] = ResourcesQueryURL(['blog', 'tag'], blog=blog, tag=tag, date_begin=date_begin,
                                      date_end=date_end, search=search)

        return request.render("website_blog.blog_post_short", values)

    # Old /blog/<blog>/feed and /blog/<blog>/<post> URLs no longer match these
    # routes, so they fall through to blog_redirect (301 -> /resources/...).
    @http.route(['/resources/<model("blog.blog"):blog>/feed'],
                type='http', auth="public", website=True, sitemap=True)
    def blog_feed(self, blog, limit='15', **kwargs):
        return super().blog_feed(blog, limit=limit, **kwargs)

    @http.route([
        '''/resources/<model("blog.blog"):blog>/<model("blog.post", "[('blog_id','=',blog.id)]"):blog_post>''',
    ], type='http', auth="public", website=True, sitemap=True)
    def blog_post(self, blog, blog_post, tag_id=None, page=1, enable_editor=None, **post):
        response = super().blog_post(blog, blog_post, tag_id=tag_id, page=page, enable_editor=enable_editor, **post)
        qcontext = getattr(response, 'qcontext', None)
        if qcontext and 'blog_url' in qcontext:
            date_begin, date_end = post.get('date_begin'), post.get('date_end')
            tag = qcontext.get('tag')
            qcontext['blog_url'] = ResourcesQueryURL(['blog', 'tag'], blog=blog_post.blog_id, tag=tag,
                                                     date_begin=date_begin, date_end=date_end)
        return response

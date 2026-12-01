from odoo import api, models, fields, _
try:  # Odoo 17
    from odoo.addons.http_routing.models.ir_http import slug
except ImportError:  # Odoo 18+: module-level slug() was replaced by ir.http._slug()
    def slug(value):
        return value.env['ir.http']._slug(value)


class Blog(models.Model):
    _inherit = 'blog.blog'

    style = fields.Selection([
        ('usual', 'Usual'),
        ('video', 'Video'),
        ('publication', 'Publication'),
        ('download', 'Download'),
    ], string='Style Type', default='usual')
    sequence = fields.Integer(string='Sequence', default=10)


class BlogPost(models.Model):
    _inherit = 'blog.post'

    style = fields.Selection(related='blog_id.style', string='Style Type', readonly=True)
    iframe = fields.Char(string='Video Iframe Code',
                         help="The iframe code to display the video in the blog post. Only used when the style is set to 'video'.")

    page_url = fields.Char(string='Extra URL')
    publication_date = fields.Date(string='Publication Date')
    download_attachment = fields.Many2one('ir.attachment', string='Download Attachment',
                                          domain="[('public', '=', True)]")
    use_form = fields.Boolean(string='Download Form', help='Use form before download')

    def _compute_website_url(self):
        super()._compute_website_url()
        for blog_post in self:
            if blog_post.id:
                blog_post.website_url = "/resources/%s/%s" % (
                    slug(blog_post.blog_id), slug(blog_post))

    erp_image = fields.Binary(string='Image', help="The image to display in the blog post. Only used when the style is set to 'publication' or 'download'.")
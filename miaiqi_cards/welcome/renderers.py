from simple_page import renderers
from django.shortcuts import get_object_or_404
from ..sections.models import TextSection
from ..postcards.models import GallerySection
from ..shop.models import ShopSection
from . import models


def save_theme_to_session(get_theme):
    def wrapper(self):
        theme = get_theme(self)
        theme_ids = list(self.section.themes.values_list('id', flat=True))
        index = theme_ids.index(theme.id)
        next_index = (index + 1) % len(theme_ids)
        self.request.session['theme'] = theme_ids[next_index]
        return theme
    return wrapper


@renderers.register(models.WelcomeSection)
class WelcomeRenderer(renderers.SectionRenderer):

    class Media:
        css = dict(all=['css/welcome.css'])
        js = ['js/welcome.js']

    @save_theme_to_session
    def get_theme(self):
        if 'theme' in self.request.GET:
            return get_object_or_404(
                self.section.themes.all(),
                id=self.request.GET['theme']
                )
        elif 'theme' in self.request.session:
            return get_object_or_404(
                self.section.themes.all(),
                id=self.request.session['theme']
                )
        else:
            return self.section.themes.first()

    def get_nav_links(self):
        links = dict()
        for section in self.page.main.select_subclasses():
            if isinstance(section, TextSection) and 'title_link' not in links:
                links['title_link'] = section
            elif isinstance(section, GallerySection) and 'image_link' not in links:
                links['image_link'] = section
            elif isinstance(section, ShopSection) and 'subtitle_link' not in links:
                links['subtitle_link'] = section
        return links

    def get_context_data(self):
        context = super().get_context_data()
        context['theme'] = self.get_theme()
        context.update(self.get_nav_links())
        return context

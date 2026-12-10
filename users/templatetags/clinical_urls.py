from django import template
from django.urls import reverse


register = template.Library()


@register.simple_tag
def clinical_url(name, hospital, *args):
    if hospital:
        return reverse(f'workspace_{name}', args=(hospital.pk, *args))
    return reverse(name, args=args)

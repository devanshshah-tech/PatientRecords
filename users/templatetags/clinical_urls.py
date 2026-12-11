from django import template
from django.urls import reverse


register = template.Library()


@register.simple_tag(takes_context=True)
def clinical_url(context, name, hospital, *args):
    if hospital:
        prefix = 'personal' if context.get('personal_review') else 'workspace'
        return reverse(f'{prefix}_{name}', args=(hospital.pk, *args))
    return reverse(name, args=args)

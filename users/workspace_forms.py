from io import BytesIO

from django import forms
from django.utils import timezone
from PIL import Image, ImageOps

from .models import Hospital, HospitalAssignment, HospitalEvent, HospitalMembership, HospitalSite
from .forms import PatientDetailsForm
from .workspace_access import capture_assignments


class CreateHospitalForm(forms.ModelForm):
    owner_email = forms.EmailField(label='First owner’s Google email')

    class Meta:
        model = Hospital
        fields = ('name', 'time_zone')


class OwnerInvitationForm(forms.Form):
    owner_email = forms.EmailField(label='Owner’s Google email')


class PlatformInvitationForm(forms.Form):
    email = forms.EmailField(label='Administrator’s Google email')

    def clean_email(self):
        return self.cleaned_data['email'].strip().lower()


class InvitationForm(forms.Form):
    email = forms.EmailField(label='Google email')
    role = forms.ChoiceField(choices=HospitalMembership.Role.choices)

    def __init__(self, *args, is_owner, **kwargs):
        super().__init__(*args, **kwargs)
        if not is_owner:
            self.fields['role'].choices = [
                (role, role.label) for role in (HospitalMembership.Role.DOCTOR, HospitalMembership.Role.INTERN)]


class MembershipForm(forms.ModelForm):
    class Meta:
        model = HospitalMembership
        fields = ('active', 'role', 'can_treat', 'review_all')
        labels = {'can_treat': 'Treat patients', 'review_all': 'Review all hospital visits'}

    def __init__(self, *args, is_owner, **kwargs):
        super().__init__(*args, **kwargs)
        if not is_owner:
            for name in ('role', 'can_treat', 'review_all'):
                self.fields[name].disabled = True

    def clean(self):
        data = super().clean()
        if data.get('role') == HospitalMembership.Role.INTERN and (data.get('can_treat') or data.get('review_all')):
            raise forms.ValidationError('Interns cannot treat patients or review clinical records.')
        return data


class HospitalSettingsForm(forms.ModelForm):
    logo_upload = forms.FileField(label='Hospital logo (PNG or JPEG)', required=False)
    remove_logo = forms.BooleanField(required=False)

    class Meta:
        model = Hospital
        fields = ('name', 'time_zone')

    def clean_logo_upload(self):
        upload = self.cleaned_data['logo_upload']
        if upload is None:
            return None
        if upload.size > 2 * 1024 * 1024:
            raise forms.ValidationError('Choose a logo smaller than 2 MB.')
        try:
            with Image.open(upload, formats=['PNG', 'JPEG']) as source, BytesIO() as output:
                if source.width * source.height > 4_000_000 or getattr(source, 'n_frames', 1) != 1:
                    raise forms.ValidationError('Choose a single logo no larger than 4 megapixels.')
                image = ImageOps.exif_transpose(source).convert('RGBA')
                image.thumbnail((640, 320))
                background = Image.new('RGB', image.size, 'white')
                background.paste(image, mask=image.getchannel('A'))
                background.save(output, 'JPEG', quality=85)
                return output.getvalue()
        except (OSError, ValueError, Image.DecompressionBombError) as error:
            raise forms.ValidationError('Choose a valid PNG or JPEG logo.') from error

    def clean(self):
        data = super().clean()
        if data.get('remove_logo') and data.get('logo_upload'):
            raise forms.ValidationError('Choose either a replacement logo or removal.')
        return data


class SiteForm(forms.ModelForm):
    class Meta:
        model = HospitalSite
        fields = ('name',)


class EventForm(forms.ModelForm):
    class Meta:
        model = HospitalEvent
        fields = ('name', 'kind', 'site')

    def __init__(self, *args, hospital, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['site'].queryset = hospital.sites.order_by('name')
        self.fields['site'].required = False


class AssignmentForm(forms.ModelForm):
    class Meta:
        model = HospitalAssignment
        fields = ('event', 'doctor', 'intern', 'starts_at', 'ends_at')
        widgets = {key: forms.DateTimeInput(attrs={'type': 'datetime-local'})
                   for key in ('starts_at', 'ends_at')}

    def __init__(self, *args, hospital, **kwargs):
        super().__init__(*args, **kwargs)
        members = hospital.memberships.filter(active=True, user__is_active=True).select_related('user')
        self.fields['event'].queryset = hospital.events.filter(archived=False).order_by('name')
        self.fields['doctor'].queryset = members.filter(can_treat=True)
        self.fields['intern'].queryset = members.filter(role=HospitalMembership.Role.INTERN)

    def clean(self):
        data = super().clean()
        start, end = data.get('starts_at'), data.get('ends_at')
        if start and end and end <= start:
            self.add_error('ends_at', 'Choose an end after the start.')
        return data


class HospitalCaptureForm(PatientDetailsForm):
    tf_shift = None
    assignment = forms.ModelChoiceField(queryset=HospitalAssignment.objects.none(), label='OPD / camp and treating doctor')

    def __init__(self, *args, member, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['assignment'].queryset = capture_assignments(member).select_related('event', 'doctor__user')
        self.order_fields(['assignment'])
        if member.can_treat:
            for field in ('name_of_intern', 'roll_number', 'academic_year'):
                self.fields.pop(field)


class VisitShareForm(forms.Form):
    grantee = forms.ModelChoiceField(queryset=HospitalMembership.objects.none(), label='Doctor')
    expires_at = forms.DateTimeField(label='Access expires',
        widget=forms.DateTimeInput(attrs={'type': 'datetime-local'}))

    def __init__(self, *args, actor, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['grantee'].queryset = actor.hospital.memberships.filter(
            active=True, can_treat=True, user__is_active=True).exclude(pk=actor.pk).select_related('user')

    def clean_expires_at(self):
        expiry = self.cleaned_data['expires_at']
        if expiry <= timezone.now():
            raise forms.ValidationError('Choose an expiry in the future.')
        return expiry

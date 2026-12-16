from io import BytesIO

from django import forms
from django.utils import formats, timezone
from PIL import Image, ImageOps

from .access import can_review
from .models import Hospital, HospitalAssignment, HospitalEvent, HospitalMembership, HospitalSite
from .forms import PatientDetailsForm
from .workspace_access import capture_assignments, treating_doctors


class CreateHospitalForm(forms.ModelForm):
    owner_email = forms.EmailField(label='First hospital administrator’s Google email')

    class Meta:
        model = Hospital
        fields = ('name', 'time_zone')


class OwnerInvitationForm(forms.Form):
    owner_email = forms.EmailField(label='Hospital administrator’s Google email')


class PlatformInvitationForm(forms.Form):
    email = forms.EmailField(label='Administrator’s Google email')

    def clean_email(self):
        return self.cleaned_data['email'].strip().lower()


class InvitationForm(forms.Form):
    email = forms.EmailField(label='Google email')

    def __init__(self, *args, invitation_role, **kwargs):
        super().__init__(*args, **kwargs)
        self.invitation_role = invitation_role

    def clean(self):
        data = super().clean()
        if self.data.get('role', self.invitation_role) != self.invitation_role:
            raise forms.ValidationError('This page only invites people for the role shown.')
        return data


class MembershipForm(forms.ModelForm):
    class Meta:
        model = HospitalMembership
        fields = ('active', 'clinical_name', 'can_treat', 'review_all')
        labels = {'clinical_name': 'Name in the treating doctor dropdown',
                  'can_treat': 'Treat patients', 'review_all': 'Review all hospital visits'}

    def __init__(self, *args, is_owner, is_self=False, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance.role in (HospitalMembership.Role.DOCTOR, HospitalMembership.Role.ASSISTANT):
            self.fields.pop('review_all')
        if self.instance.role == HospitalMembership.Role.ASSISTANT:
            self.fields.pop('clinical_name')
            self.fields.pop('can_treat')
        elif not is_owner:
            self.fields['can_treat'].disabled = True
        if is_self:
            self.fields['active'].disabled = True


class HospitalSettingsForm(forms.ModelForm):
    logo_upload = forms.FileField(label='Hospital logo (PNG or JPEG)', required=False)
    remove_logo = forms.BooleanField(required=False)

    class Meta:
        model = Hospital
        fields = ('name', 'time_zone', 'default_doctor')
        labels = {'default_doctor': 'Default treating doctor'}
        help_texts = {'default_doctor': 'Preselected for an assistant when that doctor has one active assignment for them.'}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.is_bound and 'default_doctor' not in self.data:
            self.fields['default_doctor'].disabled = True
        self.fields['default_doctor'].queryset = self.instance.memberships.filter(
            active=True, user__is_active=True, can_treat=True).select_related('user').order_by(
                'clinical_name', 'user__first_name', 'user__last_name', 'pk')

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
        fields = ('event', 'doctor', 'assistant', 'starts_at', 'ends_at')
        widgets = {key: forms.DateTimeInput(attrs={'type': 'datetime-local'})
                   for key in ('starts_at', 'ends_at')}

    def __init__(self, *args, hospital, **kwargs):
        super().__init__(*args, **kwargs)
        members = hospital.memberships.filter(active=True, user__is_active=True).select_related('user')
        self.fields['event'].queryset = hospital.events.filter(archived=False).order_by('name')
        self.fields['doctor'].queryset = members.filter(can_treat=True)
        self.fields['assistant'].queryset = members.filter(role=HospitalMembership.Role.ASSISTANT)

    def clean(self):
        data = super().clean()
        start, end = data.get('starts_at'), data.get('ends_at')
        if start and end and end <= start:
            self.add_error('ends_at', 'Choose an end after the start.')
        return data


class TreatingDoctorChoice(forms.ModelChoiceField):
    def label_from_instance(self, doctor):
        return doctor.clinical_name or doctor.user.get_full_name() or 'Doctor'


class AnandCaptureForm(PatientDetailsForm):
    treating_doctor = TreatingDoctorChoice(queryset=HospitalMembership.objects.none(), label='Treating doctor')

    def __init__(self, data=None, *, hospital, user, member=None):
        doctors = treating_doctors(hospital).select_related('user').order_by(
            'clinical_name', 'user__first_name', 'user__last_name', 'pk')
        default = member.pk if member and member.role == HospitalMembership.Role.DOCTOR else hospital.default_doctor_id
        if default and not doctors.filter(pk=default).exists():
            default = None
        if data is not None and 'treating_doctor' not in data and default:
            data = data.copy()
            data['treating_doctor'] = default
        super().__init__(data, initial={'treating_doctor': default})
        self.fields['treating_doctor'].queryset = doctors
        self.order_fields(['treating_doctor'])
        tf_doctor = hospital.legacy_tf_doctor_id
        self.tf_doctor_id = (tf_doctor if not member and not can_review(user) and tf_doctor
                             and doctors.filter(pk=tf_doctor).exists() else None)
        self.show_tf_option = (self.tf_doctor_id is not None and
                               str(self['treating_doctor'].value()) == str(self.tf_doctor_id))

    def clean(self):
        data = super().clean()
        doctor = data.get('treating_doctor')
        if data.get('tf_shift') and (doctor is None or doctor.pk != self.tf_doctor_id):
            raise forms.ValidationError('Tribhuvandas Foundation is available only for the authorized treating doctor.')
        return data


class HospitalCaptureForm(PatientDetailsForm):
    tf_shift = None
    assignment = forms.ModelChoiceField(queryset=HospitalAssignment.objects.none(), label='Treating doctor',
                                        empty_label='Choose a doctor and OPD or camp')

    def __init__(self, *args, member, original_capture=False, **kwargs):
        super().__init__(*args, **kwargs)
        assignments = HospitalAssignment.objects.none() if original_capture else (
            capture_assignments(member).select_related('event', 'doctor__user').order_by(
                'doctor__clinical_name', 'doctor__user__first_name', 'doctor__user__last_name', 'event__name', 'pk'))
        self.fields['assignment'].queryset = assignments
        default_id = member.hospital.default_doctor_id
        if not self.is_bound and default_id:
            defaults = list(assignments.filter(doctor_id=default_id).values_list('pk', flat=True)[:2])
            if len(defaults) == 1:
                self.initial['assignment'] = defaults[0]
        if member.can_treat:
            for field in ('name_of_assistant', 'roll_number', 'academic_year'):
                self.fields.pop(field)
            doctors = treating_doctors(member.hospital).select_related('user').order_by(
                'clinical_name', 'user__first_name', 'user__last_name', 'pk')
            if member.role == HospitalMembership.Role.DOCTOR or not doctors.filter(pk=default_id).exists():
                default_id = member.pk
            self.fields['treating_doctor'] = TreatingDoctorChoice(
                queryset=doctors, label='Treating doctor', initial=default_id, required=False, empty_label=None,
            )
            if original_capture or not assignments.exists():
                self.fields.pop('assignment')
            else:
                self.fields['assignment'].label = 'OPD or camp'
                self.fields['assignment'].required = False
                self.fields['assignment'].empty_label = 'Regular visit'
        self.order_fields(['treating_doctor', 'assignment'])


class VisitShareForm(forms.Form):
    grantee = forms.ModelChoiceField(queryset=HospitalMembership.objects.none(), label='Doctor')
    expires_at = forms.DateTimeField(label='Access expires',
        widget=forms.DateTimeInput(attrs={'type': 'datetime-local'}))
    share_scope = forms.ChoiceField(label='Visits to share', required=False, initial='selected',
        choices=[('all', 'All current visits you treat'), ('selected', 'Only selected visits')], widget=forms.RadioSelect)
    visits = forms.TypedMultipleChoiceField(label='Select visits', required=False, coerce=int,
        widget=forms.CheckboxSelectMultiple)

    def __init__(self, *args, actor, visits, opened_visit_id, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['grantee'].queryset = treating_doctors(actor.hospital).exclude(pk=actor.pk).select_related('user')
        self.opened_visit_id = opened_visit_id
        self.fields['visits'].initial = [opened_visit_id]
        self.fields['visits'].choices = [(visit.pk, self.visit_label(visit)) for visit in visits]

    @staticmethod
    def visit_label(visit):
        number = f'Visit {visit.visit_number}' if visit.visit_number is not None else 'Visit'
        date = formats.date_format(timezone.localtime(visit.created_at), 'j M Y, P')
        return f'{number} · {date}' + (f' · {visit.event.name}' if visit.event_id else '')

    def clean(self):
        data = super().clean()
        if data.get('share_scope') == 'selected' and not data.get('visits') and not self.has_error('visits'):
            self.add_error('visits', 'Select at least one visit.')
        if data.get('share_scope') == '' and not data.get('visits'):
            # Accept the previous single-visit form if it was opened before the update.
            data['visits'] = [self.opened_visit_id]
        return data

    def clean_expires_at(self):
        expiry = self.cleaned_data['expires_at']
        if expiry <= timezone.now():
            raise forms.ValidationError('Choose an expiry in the future.')
        return expiry

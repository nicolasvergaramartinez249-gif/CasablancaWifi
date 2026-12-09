from django import forms
from .models import Turista


class FormularioInicioSesion(forms.Form):
    email = forms.EmailField(
        label='Correo electrónico registrado',
        widget=forms.EmailInput(attrs={
            'class': 'form-control',
            'placeholder': 'tu@email.com',
            'autocomplete': 'email',
            'autofocus': True,
        }),
    )

    def clean_email(self):
        return self.cleaned_data['email'].lower()


class FormularioSolicitudEliminacion(forms.Form):
    correo = forms.EmailField(max_length=254)

    def clean_correo(self):
        return self.cleaned_data['correo'].lower()


class FormularioPortal(forms.ModelForm):
    """Formulario del portal WiFi (registro de turista)."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        opcion_vacia = [('', '- Selecciona una opción -')]
        self.fields['genero'].choices = opcion_vacia + list(Turista.OPCIONES_GENERO)
        self.fields['pais'].choices = opcion_vacia + list(
            Turista.OPCIONES_PAIS_POR_CONTINENTE
        )
        self.fields['region'].choices = opcion_vacia + list(
            Turista.OPCIONES_REGION_CHILE
        )
        self.fields['region'].required = False
        self.fields['motivo_visita'].choices = opcion_vacia + list(Turista.OPCIONES_MOTIVO_VISITA)
        self.fields['motivo_visita'].widget.attrs['id'] = 'id_motivo_visita'

        self.fields['edad'].widget.attrs.update({
            'class': 'form-control',
            'placeholder': 'Edad',
            'min': '1',
            'max': '149',
        })

        self.fields['pais_otro'].required = False
        self.fields['pais_otro'].widget.attrs.update({
            'class': 'form-control',
            'placeholder': 'Escribe el nombre de tu país',
            'id': 'id_pais_otro',
        })
        self.fields['region'].widget.attrs.update({
            'class': 'form-select',
            'id': 'id_region',
        })

        self.fields['acepta_terminos'].required = True
        self.fields['acepta_terminos'].error_messages = {
            'required': 'Debes aceptar los términos y condiciones para continuar.',
        }

    def clean_edad(self):
        edad = self.cleaned_data.get('edad')
        if edad is None:
            return edad
        if edad < 1 or edad >= 150:
            raise forms.ValidationError('La edad debe ser un número entre 1 y 149.')
        return edad

    def clean_email(self):
        email = self.cleaned_data['email'].lower()
        if Turista.objects.filter(email__iexact=email).exclude(
            pk=self.instance.pk
        ).exists():
            raise forms.ValidationError(
                'Este correo ya está registrado. Inicia sesión para continuar.'
            )
        return email

    def clean(self):
        datos = super().clean()
        pais = datos.get('pais')
        pais_otro = (datos.get('pais_otro') or '').strip()
        if pais == 'OT':
            if not pais_otro:
                self.add_error('pais_otro', 'Indica el nombre de tu país.')
            else:
                datos['pais_otro'] = pais_otro
        else:
            datos['pais_otro'] = ''
        if pais == 'CL' and not datos.get('region'):
            self.add_error('region', 'Selecciona tu región de Chile.')
        elif pais != 'CL':
            datos['region'] = ''
        return datos

    def clean_acepta_terminos(self):
        acepta = self.cleaned_data.get('acepta_terminos')
        if not acepta:
            raise forms.ValidationError(
                'Debes aceptar los términos y condiciones para continuar.'
            )
        return acepta

    class Meta:
        model = Turista
        fields = [
            'email',
            'genero',
            'edad',
            'pais',
            'pais_otro',
            'region',
            'motivo_visita',
            'acepta_terminos',
        ]
        widgets = {
            'email': forms.EmailInput(
                attrs={'class': 'form-control', 'placeholder': 'tu@email.com'}
            ),
            'genero': forms.Select(attrs={'class': 'form-select'}),
            'edad': forms.NumberInput(
                attrs={'class': 'form-control', 'placeholder': 'Edad', 'min': '1', 'max': '149'}
            ),
            'pais': forms.Select(attrs={'class': 'form-select', 'id': 'id_pais'}),
            'motivo_visita': forms.Select(attrs={'class': 'form-select'}),
            'acepta_terminos': forms.CheckboxInput(
                attrs={'class': 'form-check-input'}
            ),
        }

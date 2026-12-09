from django import forms
from django.contrib import admin
from django.core.exceptions import ValidationError
from .models import Startup, Technology
from .catalog import CATEGORIES

@admin.register(Startup)
class StartupAdmin(admin.ModelAdmin):
    list_display = ('name', 'industry', 'location', 'is_verified')
    list_filter = ('industry', 'is_verified')
    search_fields = ('name', 'location', 'technologies__name')
    filter_horizontal = ('technologies',)

class TechnologyForm(forms.ModelForm):
    category = forms.ChoiceField(choices=[(x,x) for x in CATEGORIES])
    class Meta:
        model = Technology
        fields = ('name','category')
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        old = self.instance.category
        if old and old not in CATEGORIES:
            self.fields['category'].choices = [*self.fields['category'].choices,(old,old)]
    def clean_name(self):
        name = self.cleaned_data['name'].strip()
        if Technology.objects.filter(name__iexact=name).exclude(pk=self.instance.pk).exists():
            raise ValidationError('A technology with this name already exists.')
        return name

@admin.register(Technology)
class TechnologyAdmin(admin.ModelAdmin):
    form = TechnologyForm
    list_display = ('name', 'category', 'linked_startups')
    list_filter = ('category',)
    search_fields = ('name', 'category')
    actions = None
    @admin.display(description='Linked startups')
    def linked_startups(self,obj):
        return obj.startups.count()
    def has_delete_permission(self,request,obj=None):
        return super().has_delete_permission(request,obj) and (obj is None or not obj.startups.exists())

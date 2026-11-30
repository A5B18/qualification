from django.contrib import admin

from .models import Course


@admin.register(Course)
class CoursAdmin(admin.ModelAdmin):
    list_display = ['title', 'training', 'instructor', 'is_published', 'created_at']
    list_filter = ['is_published', 'training']
    search_fields = ['title', 'content']

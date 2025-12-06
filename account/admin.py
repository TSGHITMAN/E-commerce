from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from .models import Customer, Order, OrderItem, Role, Tenant, User, Product, MenuPage, Action, Permission

admin.site.register(User)
admin.site.register(Tenant)
admin.site.register(Role)
admin.site.register(MenuPage)
admin.site.register(Action)
admin.site.register(Permission)
admin.site.register(Product)
admin.site.register(Customer)
admin.site.register(Order)
admin.site.register(OrderItem)
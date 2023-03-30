# @admin.register(EmailAccount)
# class EmailAccountAdmin(admin.ModelAdmin):
#     actions = None
#     list_display = ("email",)
#     readonly_fields = ("reset_password_link", "create_password_info")

#     def get_fields(self, request, obj=None):
#         if obj:
#             return ["email", "reset_password_link"]
#         return ["email", "create_password_info"]

#     @admin.display(description="SMTP heslo")
#     def create_password_info(self, obj):
#         return "Bude vygenerováno nefunkční heslo. Funkční lze vygenerovat po uložení."

#     @admin.display(description="SMTP heslo")
#     def reset_password_link(self, obj):
#         return format_html(
#             '<a href="{}">vygenerovat nové heslo</a>',
#             reverse("admin:reset_email_account_password", args=(obj.id,)),
#         )

def encrypt_field(apps, schema_editor, app_label, model_name, field_name):
    model = apps.get_model(app_label, model_name)
    for instance in model.objects.only(field_name).iterator():
        if getattr(instance, field_name):
            instance.save(update_fields=[field_name])


def decrypt_field(apps, schema_editor, app_label, model_name, field_name):
    model = apps.get_model(app_label, model_name)
    table = schema_editor.quote_name(model._meta.db_table)
    column = schema_editor.quote_name(model._meta.get_field(field_name).column)
    pk_column = schema_editor.quote_name(model._meta.pk.column)
    with schema_editor.connection.cursor() as cursor:
        for instance in model.objects.only(field_name).iterator():
            value = getattr(instance, field_name)
            if value:
                cursor.execute(
                    f"UPDATE {table} SET {column} = %s WHERE {pk_column} = %s",
                    [value, instance.pk],
                )

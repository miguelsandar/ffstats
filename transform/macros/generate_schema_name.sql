{#
    Por defecto dbt concatena el esquema del perfil con el del modelo ("main_gold").
    Aquí cada capa usa su nombre tal cual: staging, intermediate y gold.
#}
{% macro generate_schema_name(custom_schema_name, node) -%}
    {%- if custom_schema_name is none -%}
        {{ target.schema }}
    {%- else -%}
        {{ custom_schema_name | trim }}
    {%- endif -%}
{%- endmacro %}

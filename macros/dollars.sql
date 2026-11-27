{% macro dollars(cents) %}
  cast({{ cents }} as {{ dbt.type_numeric() }}) / 100
{% endmacro %}

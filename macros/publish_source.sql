{% macro publish_source() %}
  {# Persist the load time once so freshness can age between imports. #}
  create or replace table {{ this.incorporate(path={'identifier': this.identifier ~ '_loaded'}) }} as
  select *, current_timestamp as loaded_at from {{ this }}
{% endmacro %}

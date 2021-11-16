$(document).ready(function() {
  // using raw JS instead of jQuery because of compatibility bug in select2
  document.getElementById("id_parent").onchange = function() {
    var typeSelect = document.getElementById("id_type");
    typeSelect.value = null;
    typeSelect.dispatchEvent(new Event("change"));
  };
});

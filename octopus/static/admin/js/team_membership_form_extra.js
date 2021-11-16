$(document).ready(function() {
  // using raw JS instead of jQuery because of compatibility bug in select2
  document.getElementById("id_team").onchange = function() {
    var roleSelect = document.getElementById("id_role");
    roleSelect.value = null;
    roleSelect.dispatchEvent(new Event("change"));
  };
});

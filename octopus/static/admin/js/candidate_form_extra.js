$(document).ready(function() {
  // using raw JS instead of jQuery because of compatibility bug in select2
  document.getElementById("id_person").onchange = function(event) {
    var manualFields = document.getElementsByClassName("manual-person-data");
    for (var i = 0; i < manualFields.length; i++) {
      if (event.target.value == "") {
        manualFields[i].classList.remove("hidden");
      }
      else {
        manualFields[i].classList.add("hidden");
      }
    }
  };
});

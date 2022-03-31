$(document).ready(function() {
  // using raw JS instead of jQuery because of compatibility bug in select2

  // hiding manual person form fields when selected Person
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

  // clear nominated_by when candidates_list change
  document.getElementById("id_candidates_list").onchange = function() {
    var nominatedBySelect = document.getElementById("id_nominated_by");
    nominatedBySelect.value = null;
    nominatedBySelect.dispatchEvent(new Event("change"));
  };
});

$(document).ready(function() {
  // using raw JS instead of jQuery because of compatibility bug in select2

  // set candidates nums for certain candidates list types
  document.getElementById("id_election").onchange = function(event) {
    var name = event.target.options[event.target.options.selectedIndex].text;
    var electedNum = document.getElementById("id_elected_num");
    var substitutesNum = document.getElementById("id_substitutes_num");
    var extendedHeadNum = document.getElementById("id_extended_head_num");
    var manualFields = document.getElementsByClassName("manual-candidates-nums");

    if (name.startsWith("Senát") || name.startsWith("Prezident")) {
      electedNum.value = 1;
      substitutesNum.value = 0;
      extendedHeadNum.value = null;

      for (var i = 0; i < manualFields.length; i++) {
        manualFields[i].classList.add("hidden");
      }
    }
    else {
      electedNum.value = null;
      substitutesNum.value = null;
      extendedHeadNum.value = null;

      for (var i = 0; i < manualFields.length; i++) {
        manualFields[i].classList.remove("hidden");
      }
    }
  };
});

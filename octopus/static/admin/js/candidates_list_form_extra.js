$(document).ready(function() {
  // using raw JS instead of jQuery because of compatibility bug in select2

  // set candidates nums for certain candidates list types
  document.getElementById("id_election").onchange = function(event) {
    var name = event.target.options[event.target.options.selectedIndex].text;
    var electedNum = document.getElementById("id_elected_num");
    var substitutesNum = document.getElementById("id_substitutes_num");
    if (name.startsWith("Senát") || name.startsWith("Prezident")) {
      electedNum.value = 1;
      electedNum.disabled = true;
      substitutesNum.value = 0;
      substitutesNum.disabled = true;
    }
    else {
      electedNum.disabled = false;
      substitutesNum.disabled = false;
    }
  };
});

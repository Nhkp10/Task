document.addEventListener("DOMContentLoaded", function () {
  // Dynamically filter task assignee options when project changes in Admin Task Form
  const projectSelect = document.getElementById("id_project");
  const assigneeSelect = document.getElementById("id_assigned_to");

  if (projectSelect && assigneeSelect && assigneeSelect.dataset.membersEndpoint) {
    const endpointTemplate = assigneeSelect.dataset.membersEndpoint;

    projectSelect.addEventListener("change", function () {
      const projectId = projectSelect.value;
      const currentSelected = assigneeSelect.value;

      if (!projectId) {
        assigneeSelect.innerHTML = '<option value="">Select a project first</option>';
        return;
      }

      const url = endpointTemplate.replace("0", projectId);
      fetch(url, { headers: { "X-Requested-With": "XMLHttpRequest" } })
        .then(function (response) {
          if (!response.ok) {
            throw new Error("Failed to load project members");
          }
          return response.json();
        })
        .then(function (data) {
          assigneeSelect.innerHTML = "";
          if (!data.members || data.members.length === 0) {
            const opt = document.createElement("option");
            opt.value = "";
            opt.textContent = "No members assigned to this project";
            assigneeSelect.appendChild(opt);
            return;
          }

          const placeholder = document.createElement("option");
          placeholder.value = "";
          placeholder.textContent = "Select project member";
          assigneeSelect.appendChild(placeholder);

          data.members.forEach(function (member) {
            const opt = document.createElement("option");
            opt.value = String(member.id);
            opt.textContent = member.label;
            if (String(member.id) === String(currentSelected)) {
              opt.selected = true;
            }
            assigneeSelect.appendChild(opt);
          });
        })
        .catch(function () {
          // Keep existing options if request fails
        });
    });
  }
});

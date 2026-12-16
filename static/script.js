fetch("/dati/appartamenti")
    .then(r => r.json())
    .then(dati => {
        const t = document.getElementById("tabella");
        const colonne = Object.keys(dati[0]);

        let html = "<tr>" + colonne.map(c => "<th>" + c + "</th>").join("") + "</tr>";
        for (const riga of dati) {
                html += "<tr>" + colonne.map(c => "<td>" + riga[c] + "</td>").join("") + "</tr>";
        }
        t.innerHTML = html;
    })
    .catch(e => {
        document.body.insertAdjacentHTML("beforeend", "<p>Errore: " + e + "</p>");
    });
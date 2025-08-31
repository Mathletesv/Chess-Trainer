
//import { io } from "socket.io-client";
import { io } from "https://cdn.socket.io/4.8.1/socket.io.esm.min.js";
import { Chess } from "/static/node_modules/chess.js/dist/esm/chess.js";

const socket = io();
socket.on("connect", () => {
    console.log("Connected to server");
    //socket.emit("ping");
    let player = "player"; //prompt("Enter your name:");
    console.log("Player name: " + player);
    socket.emit("name", player);
    //socket.emit("start", {"difficulty": 1100, "style": "aggressive"});
});

socket.on("message", (message) => {
    console.log("Message from server: " + message);
});

socket.on("move", (data) => {
    console.log("Move received from server: " + JSON.stringify(data));
    moveStack.push(data.move);
    game.move(data.move);
    board.position(game.fen());
    enemyCell.textContent = game.undo().san;
    let tempTurn = turn * 2;
    enemyCell.addEventListener("click", () => {
        viewMove(tempTurn);
    });
    game.move(data.move);
    turn++;
});

socket.on("pong", () => {
    console.log("Pong received from server");
});

socket.on("game_over", (data) => {
    console.log("Game over: " + data.result);
    //alert("Game over: " + data.result);
})

document.addEventListener("keydown", (event) => {
    if (event.key === "ArrowDown") {
        viewMove((turn - 1) * 2);
    }
});

function viewMove (num) {
    if (num / 2 + 1 == turn) {
        removeTooltips();
        board.position(game.fen());
        current = true;
        return;
    }
    current = false;
    console.log("Viewing move: " + num);
    socket.emit("analyze", num);
    let newGame = new Chess();
    let moves = moveStack.slice(0, num);
    for (let move of moves) {
        try {
            newGame.move(move);
        } catch (error) {
            console.error("Invalid move: " + move);
        }
    }
    board.position(newGame.fen());
}

function removeTooltips() {
    const highlightClasses = ['highlight-aggressive', 'highlight-defensive', 'highlight-positional', 'highlight-tactical'];

    highlightClasses.forEach(cls => {
        document.querySelectorAll(`.${cls}`).forEach(el => {
            el.classList.remove(cls);
        });
    });

    for (let tooltip of tooltips) {
        tooltip.destroy();
    }
    tooltips = [];
}

socket.on("analysis", (data) => {
    if (current) return;
    removeTooltips();
    for (let key in data) {
        let elem = document.getElementsByClassName('square-' + data[key].slice(0, 2))[0];
        elem.classList.add('highlight-' + key);
        tooltips.push(tippy(elem, {
            content: key,
        }));
        elem = document.getElementsByClassName('square-' + data[key].slice(2, 4))[0];
        elem.classList.add('highlight-' + key);
        tooltips.push(tippy(elem, {
            content: key,
        }));
    }
});

function onDrop (source, target, piece, newPos, oldPos, orientation) {
    let move = source + target;
    if ((piece.startsWith('wP') && target.charAt(1) === '8' && source.charAt(1) === '7') || (piece.startsWith('bP') && target.charAt(1) === '1' && source.charAt(1) === '2')) {
        let promotionPiece = prompt("Enter the piece you want to promote to (q, r, b, n):", "q");
        if (promotionPiece === null || !['q', 'r', 'b', 'n'].includes(promotionPiece)) {
            return 'snapback';
        }
        move += promotionPiece.toLowerCase();
    }
    try {
        game.move(move);
    }
    catch (error) {
        return 'snapback';
    }
    socket.emit("move", move);
    let newRow = document.createElement("tr");
    let newCell = document.createElement("td");
    newCell.textContent = turn + ".";
    newRow.appendChild(newCell);
    let nextCell = document.createElement("td");
    nextCell.textContent = game.undo().san;
    let tempTurn = (turn - 1) * 2 + 1;
    nextCell.addEventListener("click", () => {
        viewMove(tempTurn);
    });
    newRow.appendChild(nextCell);
    enemyCell = document.createElement("td");
    enemyCell.textContent = "";
    newRow.appendChild(enemyCell);
    moveStack.push(move);
    game.move(move);
    pgn.appendChild(newRow);
    if (turn == 1) {
        pgn.style.display = "block";
    }
    // console.log('Source: ' + source)
    // console.log('Target: ' + target)
    // console.log('Piece: ' + piece)
    // console.log('New position: ' + Chessboard.objToFen(newPos))
    // console.log('Old position: ' + Chessboard.objToFen(oldPos))
    // console.log('Orientation: ' + orientation)
    // console.log('~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~')
}

function onDragStart (source, piece, position, orientation) {
    // Do not allow dragging of pieces if the game didn't start
    if (!started || !current || game.isGameOver()) {
        return false;
    }
    // Do not allow dragging of opponent's pieces
    if ((game.turn() === 'w' && piece.startsWith('b')) || (game.turn() === 'b' && piece.startsWith('w'))) {
        return false;
    }
}

var config = {
    position: 'start',
    draggable: true,
    onDragStart: onDragStart,
    onDrop: onDrop,
    pieceTheme: 'https://chessboardjs.com/img/chesspieces/alpha/{piece}.png',
}

var board = Chessboard('board', config);
var game = new Chess();
var pgn = document.getElementById('pgn');
var startBtn = document.getElementById('startBtn');
var started = false;
var select = document.getElementById('rating');
var style = document.getElementById('style');
var turn = 1;
var enemyCell;
var gameplay = document.getElementById('gameplay');
var moveStack = [];
var current = true;
var tooltips = [];
if (gameplay) {
    gameplay.style.display = "none";
}

startBtn.addEventListener('click', () => {
    if (started) {
        game = new Chess();
        board.start();
        pgn.innerHTML = "";
        turn = 1;
        enemyCell = null;
        gameplay.style.display = "none";
        started = false;
        startBtn.innerText = "Start";
        select.style.display = "";
        style.style.display = "";
        current = true;
        moveStack = [];
        removeTooltips();
        return;
    }
    started = true;
    let diff = select.options[select.selectedIndex].value;
    socket.emit("start", {"difficulty": parseInt(diff), "style": style.options[style.selectedIndex].value});
    gameplay.style.display = "flex";
    startBtn.innerText = "Restart";
    select.style.display = "none";
    style.style.display = "none";
});
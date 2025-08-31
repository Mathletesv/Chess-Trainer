import chess.pgn
import chess
import chess.engine
from flask import Flask, render_template, request
from flask_socketio import SocketIO, emit
from engine import ChessEngine

app = Flask(__name__)
app.config['SECRET_KEY'] = 'secret temp'
socketio = SocketIO(app)
lc0 = "./lc0.exe"

engines = {}
#engine = chess.engine.SimpleEngine.popen_uci([r".\lc0\lc0.exe", "-w", r".\lc0\maia-1100.pb.gz"])
#engine = chess.engine.SimpleEngine.popen_uci(r".\lc0\lc0.exe")

pgn = open("sample.pgn")
game = chess.pgn.read_game(pgn)

boards = {}
names = {}
difficulties = {}
styles = {}

# Ask Lc0 for a move
# engine = chess.engine.SimpleEngine.popen_uci(lc0)
# result = engine.play(board, chess.engine.Limit(time=1.0))
# moves = engine.analyse(board, chess.engine.Limit(time=.1), multipv=3, info=chess.engine.INFO_PV)
#print(moves)

# Print the move
#print("Lc0 recommends:", result.move)

# Clean up
#engine.quit()

# # Accessing game metadata
# print(game.headers["Event"])
# print(game.headers["Result"])

# # Iterating through moves
# board = game.board()
# for move in game.mainline_moves():
#     board.push(move)
#     #print(board)

# @app.route('/chess.js')
# def chess_js():
#     return app.send_static_file('chess.js')

@app.route('/')
def index():
    return render_template('index.html')

@socketio.on('start')
def handle_start(data):
    name = names[request.sid]
    print(f"Starting new game for {name} with data: {data}")
    difficulty = data.get('difficulty', 1500)
    start = data.get('start', False)
    style = data.get('style', 'basic')
    #print("Starting new game with difficulty:", difficulty)
    if not difficulty in engines:
        engines[difficulty] = ChessEngine(difficulty)
    board = chess.Board()
    boards[name] = board
    difficulties[name] = difficulty
    styles[name] = style
    if start:
        result = engines[difficulty].play(board, styles[name])
        boards[name].push(result)
        emit('move', {"move": result.uci()})


@socketio.on('move')
def handle_move(move):
    name = names[request.sid]
    print(move)
    board = boards[name]
    board.push(chess.Move.from_uci(move))
    if board.outcome() != None:
        #print("Game over")
        emit('game_over', {"result": board.outcome().result()})
        return
    result = engines[difficulties[name]].play(board, styles[name])
    print(result)
    print("Basic move:", engines[difficulties[name]].play(board, 'basic'))
    #print("Lc0 recommends:", result.move)
    board.push(result)
    emit('move', {"move": result.uci()})
    if board.outcome() != None:
        #print("Game over")
        emit('game_over', {"result": board.outcome().result()})

@socketio.on('analyze')
def handle_analyze(turn):
    name = names[request.sid]
    board = boards[name]
    new_board = chess.Board()
    for move in board.move_stack:
        new_board.push(move)
        turn -= 1
        if turn == 0:
            break
    engine = engines[difficulties[name]]
    moves = {
        'aggressive': engine.play(new_board, 'aggressive').uci(),
        'defensive': engine.play(new_board, 'defensive').uci(),
        'positional': engine.play(new_board, 'positional').uci(),
        'tactical': engine.play(new_board, 'tactical').uci(),
    }
    emit('analysis', moves)

@socketio.on('name')
def handle_name(name):
    print(f"For {request.sid} received name {name}")
    names[request.sid] = name
    #emit('response', {'data': f'Hello, {name}!'})

@socketio.on('connect')
def handle_connect():
    #boards[request.sid] = chess.Board()
    #print("Client connected:", request.sid)
    #emit('response', {'data': 'Connected to server'})
    pass

@socketio.on('ping')
def handle_ping():
    print("Ping received")
    emit("pong")

if __name__ == '__main__':
    socketio.run(app)

### Tasks
# finish styles
# make way to preview all style moves
# finish ui
# gg
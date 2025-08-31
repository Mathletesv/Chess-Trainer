import chess.pgn
import chess
import chess.engine
import random

piece_values = {
    chess.PAWN: 1,
    chess.KNIGHT: 3,
    chess.BISHOP: 3,
    chess.ROOK: 5,
    chess.QUEEN: 9,
    chess.KING: 0 }

def randset(moves, scores):
    scores = [3 ** x for x in scores] # for seeing the maximum affects
    return random.choices(moves, weights=scores, k=1)[0]

def aggressive(moveset, board):
    moves = []
    scores = []
    for move in moveset:
        #print(move)
        rank = chess.square_rank(move[0].to_square)
        file = chess.square_file(move[0].to_square)
        score = 0
        if board.piece_at(move[0].from_square).piece_type == chess.PAWN:
            score -= 3
        if (rank > 3) == (board.turn == chess.WHITE):
            score += board.is_capture(move[0]) * 10 + board.is_en_passant(move[0]) * 10
        score += board.gives_check(move[0]) * 5
        # score += board.is_checkmate(move[0]) * 20
        enemy_king = board.king(board.turn ^ 1)
        score += 6 - chess.square_distance(move[0].to_square, enemy_king)
        score += -move[1] / 50
        score += rank if board.turn == chess.WHITE else 7 - rank 
        if file in [0, 7]:
            score -= 2
        board.push(move[0])
        for target_square in board.attacks(move[0].to_square):
            piece = board.piece_at(target_square)
            if piece and piece.color != board.turn:
                score += piece_values[piece.piece_type] / 2
        board.pop()
        moves.append(move[0])
        #print(move[1], score)
        scores.append(score)
    
    offset = min(scores)
    if (offset < 10):
        scores = [x - offset + 10 for x in scores]
    # scores = [3 ** x for x in scores]
    # # sort
    # moves, scores = zip(*sorted(zip(moves, scores), key=lambda x: x[1], reverse=True))
    # print(scores)
    # print(moves)
    #print(moves, scores)
    return randset(moves, scores)

def defensive(moveset, board):
    moves = []
    scores = []
    for move in moveset:
        #print(move)
        rank = chess.square_rank(move[0].to_square)
        score = 0
        if (rank < 4) == (board.turn == chess.WHITE):
            score += board.is_capture(move[0]) * 10 + board.is_en_passant(move[0]) * 10
        score -= board.gives_check(move[0]) * 5
        # score += board.is_checkmate(move[0]) * 20
        king = board.king(board.turn)
        score += 6 - chess.square_distance(move[0].to_square, king)
        score += 7 - rank if board.turn == chess.WHITE else rank 
        score += -move[1] / 50
        from_rank = chess.square_rank(move[0].from_square)
        to_rank = chess.square_rank(move[0].to_square)
        if (to_rank <= from_rank and board.turn == chess.WHITE) or (to_rank >= from_rank and board.turn == chess.BLACK):
            score += 3
        if board.is_attacked_by(board.turn, move[0].to_square):
            score += 2
        if board.is_castling(move[0]):
            score += 10
        if board.piece_at(move[0].from_square).piece_type == chess.PAWN:
            if chess.square_file(move[0].from_square) in [3, 4, 5]:  # Center pawn shield
                score += 2
        moves.append(move[0])
        scores.append(score)
    offset = min(scores)
    if (offset < 10):
        scores = [x - offset + 10 for x in scores]
    #print(moves, scores)
    return randset(moves, scores)

def positional(moveset, board):
    moves = []
    scores = []
    for move in moveset:
        #print(move)
        score = 0
        if board.piece_at(move[0].from_square).piece_type == chess.PAWN:
            score += 5
        if len(board.attackers(board.turn, move[0].to_square)) <= len(board.attackers(board.turn ^ 1, move[0].to_square)):
            score -= 5
        if move[0].to_square in [chess.D4, chess.E4, chess.D5, chess.E5]:
            score += 4
        piece = board.piece_at(move[0].from_square)
        if piece and piece.piece_type in [chess.KNIGHT, chess.BISHOP] and board.fullmove_number < 10:
            score += 3
        if piece and piece.piece_type == chess.QUEEN and board.fullmove_number < 10:
            score -= 5
        score -= board.is_capture(move[0]) * 10 + board.is_en_passant(move[0]) * 10
        #score -= board.gives_check(move[0]) * 5
        # score += board.is_checkmate(move[0]) * 20
        #king = board.king(board.turn)
        #score += 6 - chess.square_distance(move[0].to_square, king)
        score += int(move[0].uci()[3])
        score += min(chess.square_distance(move[0].to_square, chess.A1 if board.turn == chess.WHITE else chess.A8), chess.square_distance(move[0].to_square, chess.H1 if board.turn == chess.WHITE else chess.H8)) 
        score += -move[1] / 50
        moves.append(move[0])
        scores.append(score)
    offset = min(scores)
    if (offset < 10):
        scores = [x - offset + 10 for x in scores]
    #print(moves, scores)
    return randset(moves, scores)

def tactical(moveset, board):
    moves = []
    scores = []
    for move in moveset:
        #print(move)
        score = 0
        if board.piece_at(move[0].from_square).piece_type == chess.PAWN:
            score -= 5
        if len(board.attackers(board.turn, move[0].to_square)) <= len(board.attackers(board.turn ^ 1, move[0].to_square)):
            score += 5
        
        score += board.is_capture(move[0]) * 10 + board.is_en_passant(move[0]) * 10
        board.push(move[0])
        attacked_squares = board.attacks(move[0].to_square)
        enemy_pieces = [board.piece_at(sq) for sq in attacked_squares if board.piece_at(sq) and board.piece_at(sq).color != board.turn]
        if len(enemy_pieces) >= 2:
            score += 5
        board.pop()

        captured = board.piece_at(move[0].to_square)
        attacker = board.piece_at(move[0].from_square)
        if captured and attacker and piece_values[attacker.piece_type] < piece_values[captured.piece_type]:
            score += piece_values[captured.piece_type] - piece_values[attacker.piece_type]

        score += board.gives_check(move[0]) * 3
        # score += board.is_checkmate(move[0]) * 20
        #king = board.king(board.turn)
        #score += 6 - chess.square_distance(move[0].to_square, king)
        score += int(move[0].uci()[3])
        #score += min(chess.square_distance(move[0].to_square, chess.A1 if board.turn == chess.WHITE else chess.A8), chess.square_distance(move[0].to_square, chess.H1 if board.turn == chess.WHITE else chess.H8)) 
        score += -move[1] / 50
        moves.append(move[0])
        scores.append(score)
    offset = min(scores)
    if (offset < 10):
        scores = [x - offset + 10 for x in scores]
    #print(moves, scores)
    return randset(moves, scores)

def heuristic(pgn):
    style_scores = {
        "Aggressive": 0,
        "Defensive": 0,
        "Tactical": 0,
        "Positional": 0,
    }

    for move in pgn.mainline_moves():
        board = chess.Board()
        print(move.uci())
        board.push(move)
        
        # if move.:
        #     style_scores["Aggressive"] += 1
        #     style_scores["Tactical"] += 1
        if board.is_check():
            style_scores["Aggressive"] += 1
        elif board.is_checkmate():
            style_scores["Aggressive"] += 2
        else:
            style_scores["Defensive"] += 1
    
    return max(style_scores, key=style_scores.get)

# pgn = open("sample.pgn")
# game = chess.pgn.read_game(pgn)
# style = heuristic(game)
# print(f"The style of play is: {style}")

def test(engine):
    pgn = open("sample.pgn")
    game = chess.pgn.read_game(pgn)
    options = engine.analyse(game.board(), chess.engine.Limit(time=.1), multipv=5, info=chess.engine.INFO_PV)
    #print("Options:", options)
    moveset = [move['pv'][0] for move in options if 'pv' in move]
    scores = []
    #print("Moveset:", moveset)
    for move in moveset:
        game.board().push(move)
        analysis = engine.analyse(game.board(), chess.engine.Limit(time=.1), info=chess.engine.INFO_SCORE)
        scores.append((move, analysis['score'].relative.score()))
        game.board().pop()
    #print("Scores:", scores)
    ag = aggressive(game.mainline_moves(), game.board())
    de = defensive(game.mainline_moves(), game.board())
    po = positional(game.mainline_moves(), game.board())
    ta = tactical(game.mainline_moves(), game.board())
    print(f"Aggressive: {ag}, Defensive: {de}, Positional: {po}, Tactical: {ta}")

if __name__ == "__main__":
    engine = chess.engine.SimpleEngine.popen_uci([r".\lc0\lc0.exe", "-w", f"./lc0/maia-1500.pb.gz"])
    test(engine)
    engine.quit()
    engine.close()

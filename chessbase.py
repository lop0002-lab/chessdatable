import sqlite3

# Central path to the SQLite database used by both the CLI and Flask app.
DATABASE = r"C:\Users\felix\Desktop\ComputingDatabase\chessbase.db" # Update this path to where your chessbase.db file is located

# Query 1: non-titled players with stronger rapid than blitz ratings and a positive rating change.
def get_query1():
    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()
    # The SQL joins the player, FIDE, and rating-update tables, then sorts by the strongest rapid rating first.
    sql = """SELECT
    Players."PlayerID (PK)",
    Players."Player Name",
    FIDE."Rapid Rating"     AS CurrentRapid,
    FIDE."Blitz Rating"     AS CurrentBlitz,
    FIDE."Classical Rating" AS CurrentClassical,
    FIDERatingUpd."EloChangeQuick"    AS RapidChange,
    FIDERatingUpd."EloChangeStandard" AS ClassicalChange
FROM Players, FIDE, FIDERatingUpd
WHERE Players."FIDE ID (PK)" = FIDE."FIDE ID (PK)"
  AND Players."PlayerID (PK)" = FIDERatingUpd."PlayerID (FK)"
  AND (FIDE.Title IS NULL OR FIDE.Title = '')
  AND FIDE."Rapid Rating" > FIDE."Blitz Rating"
  AND (FIDERatingUpd."EloChangeQuick" > 0 OR FIDERatingUpd."EloChangeStandard" > 0)
ORDER BY FIDE."Rapid Rating" DESC;"""
    
    cursor.execute(sql) # Execute the SQL query
    records = cursor.fetchall()
    conn.close()
    return records

# Query 2: IM and GM players in decisive games with low centipawn loss for both sides.
def get_query2():
    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()

    # This query keeps only decisive games where both players stayed under the centipawn-loss threshold.
    sql="""SELECT
    ChessGames."EvaluationID (PK)" AS GameID,
    ChessGames."White Player",
    ChessGames."Black Player",
    ChessGames.Result,
    Evaluation."CentipawnLossWhite",
    Evaluation."CentipawnLossBlack",
    (SELECT FIDE.Title FROM FIDE, Players
     WHERE Players."Player Name" = ChessGames."White Player"
       AND Players."FIDE ID (PK)" = FIDE."FIDE ID (PK)") AS WhiteTitle,
    (SELECT FIDE.Title FROM FIDE, Players
     WHERE Players."Player Name" = ChessGames."Black Player"
       AND Players."FIDE ID (PK)" = FIDE."FIDE ID (PK)") AS BlackTitle
FROM ChessGames, Evaluation
WHERE ChessGames."EvaluationID (PK)" = Evaluation."EvaluationID (PK)"
  AND Evaluation.MoveClass = 'Decisive'
  AND ChessGames.Result IN ('1-0', '0-1')
  AND Evaluation."CentipawnLossWhite" < 60
  AND Evaluation."CentipawnLossBlack" < 60
  AND (SELECT FIDE.Title FROM FIDE, Players
       WHERE Players."Player Name" = ChessGames."White Player"
         AND Players."FIDE ID (PK)" = FIDE."FIDE ID (PK)") IN ('IM', 'GM')
  AND (SELECT FIDE.Title FROM FIDE, Players
       WHERE Players."Player Name" = ChessGames."Black Player"
         AND Players."FIDE ID (PK)" = FIDE."FIDE ID (PK)") IN ('IM', 'GM')
ORDER BY (Evaluation."CentipawnLossWhite" + Evaluation."CentipawnLossBlack") ASC;"""

    cursor.execute(sql) # Execute the SQL query
    records = cursor.fetchall()
    conn.close()
    return records

# Query 3: white wins where White was rated lower than Black.
def get_query3(): 
    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()

    # The inner query isolates White wins, and the outer query filters for rating upsets.
    sql="""SELECT
    GameID,
    WhitePlayer,
    BlackPlayer,
    Result,
    WhiteRating,
    BlackRating,
    (BlackRating - WhiteRating) AS RatingDifference
FROM (
    SELECT
        ChessGames."EvaluationID (PK)" AS GameID,
        ChessGames."White Player"      AS WhitePlayer,
        ChessGames."Black Player"      AS BlackPlayer,
        ChessGames.Result,
        (SELECT FIDE."Classical Rating" FROM FIDE, Players
         WHERE Players."Player Name" = ChessGames."White Player"
           AND Players."FIDE ID (PK)" = FIDE."FIDE ID (PK)") AS WhiteRating,
        (SELECT FIDE."Classical Rating" FROM FIDE, Players
         WHERE Players."Player Name" = ChessGames."Black Player"
           AND Players."FIDE ID (PK)" = FIDE."FIDE ID (PK)") AS BlackRating
    FROM ChessGames
    WHERE ChessGames.Result = '1-0'
)
WHERE WhiteRating < BlackRating
ORDER BY RatingDifference DESC;"""

    cursor.execute(sql) # Execute the SQL query
    records = cursor.fetchall()
    conn.close()
    return records

# Query 4: winners with a classical rating below 2100.
def get_query4():
    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()

    # UNION combines wins by White and wins by Black into one result set.
    sql="""SELECT
    ChessGames."EvaluationID (PK)" AS GameID,
    ChessGames."White Player"      AS Winner,
    ChessGames."Black Player"      AS Loser,
    ChessGames.Result,
    PlayerGame.Date,
    PlayerGame.Event,
    FIDE."Classical Rating"        AS WinnerClassical
FROM ChessGames, PlayerGame, Players, FIDE
WHERE ChessGames.Result = '1-0'
  AND Players."Player Name" = ChessGames."White Player"
  AND PlayerGame."PlayerID (FK)" = Players."PlayerID (PK)"
  AND Players."FIDE ID (PK)" = FIDE."FIDE ID (PK)"
  AND FIDE."Classical Rating" < 2100

UNION

SELECT
    ChessGames."EvaluationID (PK)" AS GameID,
    ChessGames."Black Player"      AS Winner,
    ChessGames."White Player"      AS Loser,
    ChessGames.Result,
    PlayerGame.Date,
    PlayerGame.Event,
    FIDE."Classical Rating"        AS WinnerClassical
FROM ChessGames, PlayerGame, Players, FIDE
WHERE ChessGames.Result = '0-1'
  AND Players."Player Name" = ChessGames."Black Player"
  AND PlayerGame."PlayerID (FK)" = Players."PlayerID (PK)"
  AND Players."FIDE ID (PK)" = FIDE."FIDE ID (PK)"
  AND FIDE."Classical Rating" < 2100

ORDER BY WinnerClassical ASC;"""

    cursor.execute(sql) # Execute the SQL query
    records = cursor.fetchall()
    conn.close()
    return records

# Query 5: titled European players from the selected federations.
def get_query5():
    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()

    # This query returns only the federations and title categories used in the original project.
    sql="""SELECT
    Players."Player Name",
    FIDE.Title,
    Players."FedCode (FK)" AS Federation
FROM Players, FIDE
WHERE Players."FIDE ID (PK)" = FIDE."FIDE ID (PK)"
  AND Players."FedCode (FK)" IN ('RUS','ROU','GBR','GER','FRA','NOR','ITA')
  AND FIDE.Title IN ('GM','IM','FM','CM')
ORDER BY FIDE.Title, Players."Player Name";"""

    cursor.execute(sql) # Execute the SQL query
    records = cursor.fetchall()
    conn.close()
    return records

def prompt_int(label): # Prompt the user for an integer input with validation.
    while True:
        try:
            return int(input(label)) # Convert the input to an integer before returning it.
        except ValueError:
            print("Please enter a valid integer.")


def prompt_optional_text(label): # Prompt the user for optional text input, returning None if the input is empty.
    value = input(label).strip()
    return value if value else None

# Prompt the user for an optional integer input, returning None if the input is empty, with validation.
def prompt_optional_int(label):
    value = input(label).strip()
    if not value:
        return None
    while True:
        try:
            return int(value)
        except ValueError:
            value = input("Please enter a valid integer or leave blank: ").strip()
            if not value:
                return None

# Insert a single row into the requested table and return success or the database error.
def insert_row(table_name, columns, values):
    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()

    placeholders = ", ".join(["?"] * len(columns))
    column_list = ", ".join(f'"{column}"' for column in columns)
    sql = f"INSERT INTO {table_name} ({column_list}) VALUES ({placeholders})"

    try: 
        cursor.execute(sql, values) # Execute the SQL insert statement with the provided values.
        conn.commit()
        return True, None
    except sqlite3.DatabaseError as exc:
        conn.rollback()
        return False, exc
    finally:
        conn.close()


def insert_player_record(): # Prompt the user for player information and insert a new record into the Players table.
    player_id = prompt_int('Player ID: ')
    player_name = input('Player name: ').strip()
    fide_id = prompt_int('FIDE ID: ')
    fed_code = input('Federation code: ').strip()

    ok, error = insert_row( # Insert a new record into the Players table.
        'Players',
        ['PlayerID (PK)', 'Player Name', 'FIDE ID (PK)', 'FedCode (FK)'],
        [player_id, player_name, fide_id, fed_code],
    )
    if ok:
        print('Player record inserted.')
    else:
        print(f'Insert failed: {error}')


def insert_fide_record(): # Prompt the user for FIDE information and insert a new record into the FIDE table.
    fide_id = prompt_int('FIDE ID: ')
    dob = prompt_optional_text('DOB (YYYY-MM-DD, optional): ')
    classical_rating = prompt_optional_int('Classical rating (optional): ')
    rapid_rating = prompt_optional_int('Rapid rating (optional): ')
    blitz_rating = prompt_optional_int('Blitz rating (optional): ')
    title = prompt_optional_text('Title (leave blank for none): ')

    ok, error = insert_row(
        'FIDE',
        ['FIDE ID (PK)', 'DOB', 'Classical Rating', 'Rapid Rating', 'Blitz Rating', 'Title'],
        [fide_id, dob, classical_rating, rapid_rating, blitz_rating, title],
    )
    if ok:
        print('FIDE record inserted.')
    else:
        print(f'Insert failed: {error}')


def insert_chess_game_record(): # Prompt the user for chess game information and insert a new record into the ChessGames table.
    game_pgn = prompt_optional_text('Game PGN (optional): ')
    evaluation_id = prompt_int('Evaluation ID: ')
    white_player = input('White player: ').strip()
    black_player = input('Black player: ').strip()
    result = input('Result (1-0, 0-1, or 1/2-1/2): ').strip()
    move_count = prompt_optional_int('Move count (optional): ')

    ok, error = insert_row(
        'ChessGames',
        ['Game_PGN (Blob)', 'White Player', 'Black Player', 'Result', 'Move Count', 'EvaluationID (PK)'],
        [game_pgn, white_player, black_player, result, move_count, evaluation_id],
    )
    if ok:
        print('Chess game record inserted.')
    else:
        print(f'Insert failed: {error}')


def insert_evaluation_record(): # Prompt the user for evaluation details and insert a new record into Evaluation.
    game_pgn = prompt_optional_text('Game PGN (optional): ')
    evaluation_id = prompt_int('Evaluation ID: ')
    stockfish_review = prompt_optional_text('Stockfish review (optional): ')
    centipawn_loss_white = prompt_optional_int('Centipawn loss for White (optional): ')
    centipawn_loss_black = prompt_optional_int('Centipawn loss for Black (optional): ')
    move_class = input('Move class: ').strip()

    ok, error = insert_row(
        'Evaluation',
        ['Game_PGN (FK)', 'EvaluationID (PK)', 'StockfishReview', 'CentipawnLossWhite', 'CentipawnLossBlack', 'MoveClass'],
        [game_pgn, evaluation_id, stockfish_review, centipawn_loss_white, centipawn_loss_black, move_class],
    )
    if ok:
        print('Evaluation record inserted.')
    else:
        print(f'Insert failed: {error}')


def insert_player_game_record(): # Prompt the user for player-game details and insert a new record into PlayerGame.
    player_id = prompt_int('Player ID: ')
    colours = prompt_optional_text('Colours (optional): ')
    result_pk = prompt_optional_text('Result key (optional): ')
    win_rate = prompt_optional_int('Win rate (optional): ')
    date = input('Date: ').strip()
    event = input('Event: ').strip()

    ok, error = insert_row(
        'PlayerGame',
        ['PlayerID (FK)', 'Colours', 'Result (PK)', 'WinRate', 'Date', 'Event'],
        [player_id, colours, result_pk, win_rate, date, event],
    )
    if ok:
        print('Player game record inserted.')
    else:
        print(f'Insert failed: {error}')


def insert_federation_record(): # Prompt the user for federation details and insert a new record into Federation.
    fed_code = input('Fed code: ').strip()
    fed_quick_rating = prompt_optional_int('Fed quick rating (optional): ')
    fed_standard_rating = prompt_optional_int('Fed standard rating (optional): ')
    fed_quick_res = prompt_optional_text('Fed quick res (optional): ')
    fed_standard_res = prompt_optional_text('Fed standard res (optional): ')

    ok, error = insert_row(
        'Federation',
        ['FedCode (PK)', 'Fed Quick Rating', 'Fed Standard Rating', 'Fed Quick Res', 'Fed Standard Res'],
        [fed_code, fed_quick_rating, fed_standard_rating, fed_quick_res, fed_standard_res],
    )
    if ok:
        print('Federation record inserted.')
    else:
        print(f'Insert failed: {error}')


def insert_fide_rating_update_record(): # Prompt the user for a FIDE rating update and insert a new record.
    opponent_id = prompt_optional_int('Opponent ID (optional): ')
    player_id = prompt_int('Player ID: ')
    elo_change_standard = prompt_optional_int('Elo change standard (optional): ')
    elo_change_quick = prompt_optional_int('Elo change quick (optional): ')
    games_played = prompt_optional_int('Games played (optional): ')

    ok, error = insert_row(
        'FIDERatingUpd',
        ['OpponentID', 'PlayerID (FK)', 'EloChangeStandard', 'EloChangeQuick', 'GamesPlayed'],
        [opponent_id, player_id, elo_change_standard, elo_change_quick, games_played],
    )
    if ok:
        print('FIDERatingUpd record inserted.')
    else:
        print(f'Insert failed: {error}')


def insert_fed_rating_update_record(): # Prompt the user for a federation rating update and insert a new record.
    opponent_id = prompt_optional_int('Opponent ID (optional): ')
    player_id = prompt_int('Player ID: ')
    elo_change_standard_n = prompt_optional_int('Elo change standard N (optional): ')
    elo_change_quick_n = prompt_optional_int('Elo change quick N (optional): ')
    games_played_n = prompt_optional_int('Games played N (optional): ')

    ok, error = insert_row(
        'FedRatingUpd',
        ['OpponentID', 'PlayerID (FK)', 'EloChangeStandardN', 'EloChangeQuickN', 'GamesPlayedN'],
        [opponent_id, player_id, elo_change_standard_n, elo_change_quick_n, games_played_n],
    )
    if ok:
        print('FedRatingUpd record inserted.')
    else:
        print(f'Insert failed: {error}')


MAIN_QUERY = 1
MAIN_INSERT = 2
MAIN_REMOVE = 3
MAIN_QUIT = 4

QUERY_1 = 1
QUERY_2 = 2
QUERY_3 = 3
QUERY_4 = 4
QUERY_5 = 5
BACK_TO_MAIN = 0

INSERT_PLAYERS = 1
INSERT_FIDE = 2
INSERT_CHESS_GAMES = 3
INSERT_EVALUATION = 4
INSERT_PLAYER_GAME = 5
INSERT_FEDERATION = 6
INSERT_FIDE_RATING_UPD = 7
INSERT_FED_RATING_UPD = 8


def print_main_menu(): # Show the top-level CLI menu.
    print("Chessbase Menu")
    print("--------------")
    print("1: Query")
    print("2: Insert data")
    print("3: Remove data")
    print("4: Quit")
    print()


def print_query_menu(): # Show the CLI menu for running query reports.
    print("Query Menu")
    print("----------")
    print("0: Back to Main Menu")
    print(f"{QUERY_1}: Find all players who are not titled, have a higher rapid rating than blitz rating, and have had a positive rating change in either rapid or classical")
    print(f"{QUERY_2}: Find the strongest chess players (IM and GM) who have had a decisive chess game where the centipawn loss is < 60 for BOTH Players")
    print(f"{QUERY_3}: Find all the games that were upsets where the white player wins")
    print(f"{QUERY_4}: Find all players with FIDE Classical < 2100 who has won a game")
    print(f"{QUERY_5}: Find all the European chess players who have a title")
    print()


def print_insert_menu(): # Show the CLI menu for inserting new rows.
    print("Insert data menu")
    print("----------------")
    print("0: Back to Main Menu")
    print(f"{INSERT_PLAYERS}: Insert a record into Players")
    print(f"{INSERT_FIDE}: Insert a record into FIDE")
    print(f"{INSERT_CHESS_GAMES}: Insert a record into ChessGames")
    print(f"{INSERT_EVALUATION}: Insert a record into Evaluation")
    print(f"{INSERT_PLAYER_GAME}: Insert a record into PlayerGame")
    print(f"{INSERT_FEDERATION}: Insert a record into Federation")
    print(f"{INSERT_FIDE_RATING_UPD}: Insert a record into FIDERatingUpd")
    print(f"{INSERT_FED_RATING_UPD}: Insert a record into FedRatingUpd")
    print()


def print_remove_menu(): # Display the placeholder remove-data menu.
    print("Remove data menu")
    print("----------------")
    print("Remove data is not implemented yet.")
    print("Press Enter to return to the main menu.")
    input()


def handle_query_menu(): # Repeatedly prompt for a query until the user returns to the main menu.
    while True:
        print_query_menu()
        try:
            cmd = int(input("Enter command number: "))
        except ValueError:
            print("Please enter a valid integer command.")
            continue

        if cmd == BACK_TO_MAIN:
            return

        if cmd == QUERY_1:
            records = get_query1()
            print("PlayerID  Player Name                     Rapid   Blitz   Classical  Rapid+  Classical+")
            print("-----------------------------------------------------------------------------------")
            for r in records:
                print(f"{r[0]:<9} {r[1]:<30} {r[2]:<7} {r[3]:<7} {r[4]:<9} {r[5]:<7} {r[6]}")
            print()

        elif cmd == QUERY_2:
            records = get_query2()
            print("GameID  White                     Black                     Result  CPLW  CPLB  WTitle  BTitle")
            print("-------------------------------------------------------------------------------------------")
            for r in records:
                print(f"{r[0]:<7} {r[1]:<25} {r[2]:<25} {r[3]:<7} {r[4]:<5} {r[5]:<5} {r[6]:<6} {r[7]}")
            print()

        elif cmd == QUERY_3:
            records = get_query3()
            print("GameID  White                     Black                     Result  WhiteR  BlackR  Diff")
            print("-----------------------------------------------------------------------------------")
            for r in records:
                print(f"{r[0]:<7} {r[1]:<25} {r[2]:<25} {r[3]:<7} {r[4]:<7} {r[5]:<7} {r[6]}")
            print()

        elif cmd == QUERY_4:
            records = get_query4()
            print("GameID  Winner                    Loser                     Result  Date       Event                      WinnerClassical")
            print("-----------------------------------------------------------------------------------------------------------------------")
            for r in records:
                print(f"{r[0]:<7} {r[1]:<25} {r[2]:<25} {r[3]:<7} {r[4]:<10} {r[5]:<25} {r[6]}")
            print()

        elif cmd == QUERY_5:
            records = get_query5()
            print("Player Name                     Title  Federation")
            print("-------------------------------------------------")
            for r in records:
                print(f"{r[0]:<30} {r[1]:<6} {r[2]}")
            print()

        else:
            print("----- Invalid option -------")
            print()


def handle_insert_menu(): # Repeatedly prompt for an insert action until the user returns to the main menu.
    while True:
        print_insert_menu()
        try:
            cmd = int(input("Enter command number: "))
        except ValueError:
            print("Please enter a valid integer command.")
            continue

        if cmd == BACK_TO_MAIN:
            return

        if cmd == INSERT_PLAYERS:
            insert_player_record()
            print()

        elif cmd == INSERT_FIDE:
            insert_fide_record()
            print()

        elif cmd == INSERT_CHESS_GAMES:
            insert_chess_game_record()
            print()

        elif cmd == INSERT_EVALUATION:
            insert_evaluation_record()
            print()

        elif cmd == INSERT_PLAYER_GAME:
            insert_player_game_record()
            print()

        elif cmd == INSERT_FEDERATION:
            insert_federation_record()
            print()

        elif cmd == INSERT_FIDE_RATING_UPD:
            insert_fide_rating_update_record()
            print()

        elif cmd == INSERT_FED_RATING_UPD:
            insert_fed_rating_update_record()
            print()

        else:
            print("----- Invalid option -------")
            print()


def main(): # Run the interactive command-line interface.
    while True:
        print_main_menu()
        try:
            cmd = int(input("Enter command number: "))
        except ValueError:
            print("Please enter a valid integer command.")
            continue

        if cmd == MAIN_QUERY:
            handle_query_menu()
        elif cmd == MAIN_INSERT:
            handle_insert_menu()
        elif cmd == MAIN_REMOVE:
            print_remove_menu()
        elif cmd == MAIN_QUIT:
            print("Goodbye")
            break
        else:
            print("----- Invalid option -------")
            print()


if __name__ == "__main__":
    main()